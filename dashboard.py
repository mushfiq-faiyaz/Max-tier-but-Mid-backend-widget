"""
Max Dashboard routes:
- Login / Auth verification
- Leads management (list, update status, delete)
- Questions asked & content gaps (events)
- CSV export
- Serves Max dashboard (dashboard.html / admin.html)
"""
import hmac
import hashlib
import os
import time
import secrets
from collections import defaultdict
from dotenv import load_dotenv
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import Optional

from client_config import CLINIC_ID, CLIENT_NAME
from leads_db import (
    get_leads, update_lead_status, delete_lead,
    get_events, export_leads_csv, clear_all_chat_history
)
from rag_engine import clear_response_cache
from security import get_client_ip

load_dotenv()

ADMIN_PASSWORD = (os.getenv("ADMIN_PASSWORD") or "").strip()
AUTH_TOKEN = (os.getenv("AUTH_TOKEN") or "").strip()
DASHBOARD_SECRET = (os.getenv("DASHBOARD_SECRET") or "").strip()

router = APIRouter()

TOKEN_TTL = 8 * 60 * 60  # 8 hours

# --- Login brute-force protection ---
_login_attempts: dict[str, list[float]] = defaultdict(list)
_MAX_LOGIN_ATTEMPTS = 10
_LOGIN_WINDOW = 900  # 15 minutes


def _check_rate(ip: str) -> bool:
    now = time.time()
    _login_attempts[ip] = [t for t in _login_attempts[ip] if now - t < _LOGIN_WINDOW]
    return len(_login_attempts[ip]) < _MAX_LOGIN_ATTEMPTS


def _verify_auth(provided_token: Optional[str]) -> bool:
    """Verify provided token/password against ADMIN_PASSWORD or AUTH_TOKEN or HMAC token."""
    if not provided_token:
        return False

    tok = provided_token.strip()

    # 1. Plain clinic passcode / admin password match
    if ADMIN_PASSWORD and secrets.compare_digest(tok, ADMIN_PASSWORD.strip()):
        return True
    if AUTH_TOKEN and secrets.compare_digest(tok, AUTH_TOKEN.strip()):
        return True

    # 2. HMAC-signed token match (payload = clinic_id|ts|sig)
    if not DASHBOARD_SECRET:
        return False
    try:
        parts = tok.split("|")
        if len(parts) == 3:
            cid, ts_str, sig = parts
            age = time.time() - int(ts_str)
            if cid == CLINIC_ID and 0 <= age <= TOKEN_TTL:
                expected = hmac.new(
                    DASHBOARD_SECRET.encode(),
                    f"{cid}|{ts_str}".encode(),
                    hashlib.sha256
                ).hexdigest()
                if hmac.compare_digest(sig, expected):
                    return True
    except Exception:
        pass

    return False


def _require_auth(x_auth_token: Optional[str] = None, x_dashboard_token: Optional[str] = None):
    token = x_auth_token or x_dashboard_token
    if not _verify_auth(token):
        raise HTTPException(status_code=401, detail="Unauthorized")


class StatusUpdate(BaseModel):
    status: str


class LoginRequest(BaseModel):
    password: str


# =========================================================================
# MAX DASHBOARD API ENDPOINTS (called by admin.html / dashboard.html)
# =========================================================================

@router.get("/api/dashboard")
def get_dashboard_data(
    request: Request,
    x_auth_token: Optional[str] = Header(None),
    x_dashboard_token: Optional[str] = Header(None)
):
    ip = get_client_ip(request)
    if not _check_rate(ip):
        raise HTTPException(status_code=429, detail="Too many attempts. Try again later.")

    _require_auth(x_auth_token, x_dashboard_token)
    _login_attempts[ip].clear()

    leads = get_leads(CLINIC_ID)
    events, gap_events = get_events(CLINIC_ID, limit=100)

    total_llm = len([e for e in events if e.get("type") in ("llm_query", "fast_path", "gap", "cache_hit")])

    return {
        "leads": leads,
        "events": events,
        "gap_events": gap_events,
        "feedback": [],
        "totals": {
            "leads": len(leads),
            "llm_queries": total_llm
        }
    }


@router.post("/api/leads/{lead_id}/status")
def api_update_status(
    lead_id: str,
    req: StatusUpdate,
    x_auth_token: Optional[str] = Header(None),
    x_dashboard_token: Optional[str] = Header(None)
):
    _require_auth(x_auth_token, x_dashboard_token)
    st = req.status.strip().lower()
    if st not in ("new", "contacted", "booked", "lost"):
        raise HTTPException(status_code=400, detail="Invalid status")

    update_lead_status(CLINIC_ID, lead_id, st)
    return {"status": "success"}


@router.delete("/api/leads/{lead_id}")
def api_delete_lead(
    lead_id: str,
    x_auth_token: Optional[str] = Header(None),
    x_dashboard_token: Optional[str] = Header(None)
):
    _require_auth(x_auth_token, x_dashboard_token)
    delete_lead(CLINIC_ID, lead_id)
    return {"status": "success"}


@router.delete("/api/chat-history")
def api_clear_chat_history(
    x_auth_token: Optional[str] = Header(None),
    x_dashboard_token: Optional[str] = Header(None)
):
    _require_auth(x_auth_token, x_dashboard_token)
    deleted = clear_all_chat_history(CLINIC_ID)
    clear_response_cache()
    return {"status": "success", "deleted": deleted}


@router.get("/api/leads/export")
def api_export_leads(
    x_auth_token: Optional[str] = Header(None),
    x_dashboard_token: Optional[str] = Header(None)
):
    _require_auth(x_auth_token, x_dashboard_token)
    csv_data = export_leads_csv(CLINIC_ID)
    return StreamingResponse(
        iter([csv_data]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads.csv"}
    )


# =========================================================================
# LEGACY / LITE DASHBOARD ROUTES (backwards compatibility)
# =========================================================================

def _make_token():
    if not DASHBOARD_SECRET:
        raise HTTPException(status_code=500, detail="Server authentication is not configured")
    ts = str(int(time.time()))
    payload = f"{CLINIC_ID}|{ts}"
    sig = hmac.new(DASHBOARD_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()
    return f"{payload}|{sig}"


@router.post("/dashboard/login")
def login(req: LoginRequest, request: Request):
    ip = get_client_ip(request)
    if not _check_rate(ip):
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")
    _login_attempts[ip].append(time.time())

    if not _verify_auth(req.password):
        raise HTTPException(status_code=401, detail="Invalid password")

    _login_attempts[ip].clear()
    return {"token": _make_token(), "client_name": CLIENT_NAME, "expires_in": TOKEN_TTL}


@router.get("/dashboard/leads")
def list_leads(x_dashboard_token: Optional[str] = Header(None), x_auth_token: Optional[str] = Header(None)):
    _require_auth(x_auth_token, x_dashboard_token)
    return {"leads": get_leads(CLINIC_ID)}


@router.post("/dashboard/leads/{lead_id}/status")
def set_status(lead_id: str, req: StatusUpdate, x_dashboard_token: Optional[str] = Header(None), x_auth_token: Optional[str] = Header(None)):
    _require_auth(x_auth_token, x_dashboard_token)
    update_lead_status(CLINIC_ID, lead_id, req.status.lower())
    return {"success": True}


@router.delete("/dashboard/leads/{lead_id}")
def remove_lead(lead_id: str, x_dashboard_token: Optional[str] = Header(None), x_auth_token: Optional[str] = Header(None)):
    _require_auth(x_auth_token, x_dashboard_token)
    delete_lead(CLINIC_ID, lead_id)
    return {"success": True}


# =========================================================================
# SERVE DASHBOARD HTML
# =========================================================================

@router.get("/dashboard")
@router.get("/dashboard.html")
@router.get("/admin")
@router.get("/admin.html")
def serve_dashboard():
    return FileResponse("dashboard.html")
