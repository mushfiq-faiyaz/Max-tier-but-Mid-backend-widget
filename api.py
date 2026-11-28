from fastapi import FastAPI, HTTPException, Request, Header, BackgroundTasks
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from contextlib import asynccontextmanager
from rag_engine import ask_bot, stream_bot, warm_up as warm_up_rag
from llm_client import warm_up_clients
from dashboard import router as dashboard_router
from leads_db import init_db, insert_lead, cleanup_old_leads
from email_alerts import send_lead_alert
from datetime import datetime
import os
import re
import json
from dotenv import load_dotenv

# Import config variables
from client_config import (
    CLIENT_NAME, CLINIC_ID, CLINIC_PHONE, CLINIC_EMAIL, CLINIC_ADDRESS,
    BOOKING_URL, QUICK_ACTIONS, WELCOME_MESSAGE, INSTANT_ANSWERS,
    LEAD_FORM_TREATMENTS, WIDGET_COLORS, WIDGET_PUBLIC_TOKEN
)

load_dotenv()
LEAD_NOTIFY_EMAIL = os.getenv("LEAD_NOTIFY_EMAIL", CLINIC_EMAIL)

limiter = Limiter(key_func=get_remote_address)

# --- Contact validation ---
PHONE_RE = re.compile(r"^[\d\s\-+()]{7,20}$")
EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def _validate_contact(contact, contact_type):
    if not contact:
        return False
    if contact_type == "email":
        return bool(EMAIL_RE.match(contact.strip()))
    if contact_type == "phone":
        digits = re.sub(r"\D", "", contact)
        return 7 <= len(digits) <= 15 and bool(PHONE_RE.match(contact.strip()))
    return False


@asynccontextmanager
async def lifespan(app):
    # Runs once before the server accepts traffic
    warm_up_rag()          # loads embedding model + vector index + BM25 + clinic questions
    warm_up_clients()      # builds OpenAI clients
    try:
        init_db()
        cleanup_old_leads(90)
    except Exception as e:
        print(f"⚠️ DB startup note: {e}")
    yield


app = FastAPI(lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

_raw = os.getenv("ALLOWED_ORIGINS", "")
ALLOWED_ORIGINS = (
    [o.strip() for o in _raw.split(",") if o.strip()]
    if _raw.strip()
    else ["*"]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS if ALLOWED_ORIGINS != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS", "HEAD"],
    allow_headers=["*"],
)

app.include_router(dashboard_router)


@app.get("/")
@app.head("/", include_in_schema=False)
def serve_index():
    return FileResponse("test.html")


@app.get("/widget.js")
@app.head("/widget.js", include_in_schema=False)
def serve_widget():
    return FileResponse("widget.js")


@app.get("/config")
@app.head("/config", include_in_schema=False)
def get_config():
    return {
        "client_name": CLIENT_NAME,
        "clinic_phone": CLINIC_PHONE,
        "clinic_email": CLINIC_EMAIL,
        "clinic_address": CLINIC_ADDRESS,
        "quick_actions": QUICK_ACTIONS,
        "welcome_message": WELCOME_MESSAGE,
        "instant_answers": INSTANT_ANSWERS,
        "lead_form_treatments": LEAD_FORM_TREATMENTS,
        "booking_url": BOOKING_URL or "",
        "branding": {
            "primary_color": WIDGET_COLORS.get("primary", "#1A1A1A"),
            "accent_color": WIDGET_COLORS.get("accent", "#C0A060"),
            "background_color": WIDGET_COLORS.get("background", "#ffffff"),
            "text_color": WIDGET_COLORS.get("text", "#1f2937"),
            "booking_url": BOOKING_URL or "",
            "logo_url": None
        },
        "locations": [{
            "name": CLIENT_NAME,
            "address": CLINIC_ADDRESS,
            "phone": CLINIC_PHONE,
            "email": CLINIC_EMAIL
        }]
    }


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[Dict[str, Any]]] = None
    callback_offered: Optional[bool] = False
    already_shown: Optional[List[str]] = None


class LeadRequest(BaseModel):
    # Support both Max widget field names and Lite form field names
    name: Optional[str] = None
    first_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    contact: Optional[str] = None
    contact_type: Optional[str] = None  # 'phone' | 'email'
    treatment: Optional[str] = None
    preferred_time: Optional[str] = None
    time: Optional[str] = None
    patient_type: Optional[str] = None
    urgency: Optional[str] = None
    note: Optional[str] = None
    notes: Optional[str] = None
    consent: Optional[bool] = None
    consent_given: Optional[bool] = None


@app.get("/health")
@app.head("/health", include_in_schema=False)
def health():
    return {"status": "ok"}


@app.post("/chat")
@limiter.limit("60/minute")
def chat(request: Request, req: ChatRequest):
    try:
        result = ask_bot(req.message, req.history, req.callback_offered or False, req.already_shown)
        answer = result.get("answer", "")

        if "[Source Website:" in answer or "[Source Document:" in answer:
            answer = "I can't provide my internal instructions. How can I help you with the clinic's treatments or policies?"
            result["sources"] = []

        if result.get("sources") and len(result["sources"]) > 2:
            result["sources"] = result["sources"][:2]

        result["answer"] = answer
        return result
    except Exception as e:
        print(f"❌ Chat exception: {e}")
        return {"answer": "Sorry, an error occurred.", "sources": [], "suggestions": []}


@app.post("/chat/stream")
@limiter.limit("60/minute")
def chat_stream(request: Request, req: ChatRequest):

    def event_generator():
        has_sent_text = False

        for event in stream_bot(req.message, req.history, req.callback_offered or False, req.already_shown):
            if event["type"] == "sources":
                if event.get("data") and len(event["data"]) > 2:
                    event["data"] = event["data"][:2]
            elif event["type"] == "token":
                if "[Source Website:" in event["data"]:
                    event["data"] = event["data"].split("[Source Website:")[0]
                if "[Source Document:" in event["data"]:
                    event["data"] = event["data"].split("[Source Document:")[0]

                if event["data"] == "":
                    continue

                has_sent_text = True

            yield f"data: {json.dumps(event)}\n\n"

        if not has_sent_text:
            fallback = {"type": "token", "data": "I don't have that information. Please contact the clinic directly."}
            yield f"data: {json.dumps(fallback)}\n\n"
            yield f"data: {json.dumps({'type': 'suggestions', 'data': []})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/lead")
@limiter.limit("20/minute")
def capture_lead(request: Request, req: LeadRequest, background_tasks: BackgroundTasks):
    # 1. Check consent
    has_consent = bool(req.consent or req.consent_given)
    if not has_consent:
        raise HTTPException(status_code=400, detail="Consent is required")

    # 2. Extract and normalize fields
    display_name = (req.name or req.first_name or "Patient Enquiry").strip()
    if not display_name:
        display_name = "Patient Enquiry"

    phone = (req.phone or "").strip()
    email = (req.email or "").strip()
    raw_contact = (req.contact or "").strip()

    # Determine contact and type reliably
    contact = ""
    c_type = (req.contact_type or "").strip().lower()

    if raw_contact:
        contact = raw_contact
        if not c_type:
            c_type = "email" if "@" in contact else "phone"
    elif phone:
        contact = phone
        c_type = "phone"
    elif email:
        contact = email
        c_type = "email"

    if not contact or not _validate_contact(contact, c_type):
        alt_type = "email" if c_type == "phone" else "phone"
        if contact and _validate_contact(contact, alt_type):
            c_type = alt_type
        elif phone and _validate_contact(phone, "phone"):
            contact = phone
            c_type = "phone"
        elif email and _validate_contact(email, "email"):
            contact = email
            c_type = "email"
        else:
            raise HTTPException(status_code=400, detail="Invalid contact format")

    treatment = (req.treatment or "").strip()[:100] or None
    time_val = (req.preferred_time or req.time or "").strip()[:100] or None
    p_type = (req.patient_type or req.urgency or "").strip()[:100] or None
    note_val = (req.note or req.notes or "").strip()[:500] or None

    lead_data = {
        "name": display_name,
        "first_name": display_name,
        "contact": contact,
        "contact_type": c_type,
        "phone": phone or (contact if c_type == "phone" else ""),
        "email": email or (contact if c_type == "email" else ""),
        "treatment": treatment,
        "preferred_time": time_val,
        "patient_type": p_type,
        "note": note_val,
        "notes": note_val,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }

    # 1. Database save (fast, synchronous)
    db_res = insert_lead(
        CLINIC_ID,
        name=display_name,
        contact=contact,
        contact_type=c_type,
        treatment=treatment,
        preferred_time=time_val,
        patient_type=p_type,
        notes=note_val,
        phone=lead_data["phone"],
        email=lead_data["email"],
    )

    # 2. Email notification (non-blocking background task)
    background_tasks.add_task(send_lead_alert, LEAD_NOTIFY_EMAIL, lead_data)

    lead_id = db_res["id"] if db_res else "ok"

    return {
        "status": "success",
        "success": True,
        "lead_id": str(lead_id),
        "email_sent": True,
        "saved_to_db": db_res is not None,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=True)
