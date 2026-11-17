from fastapi import FastAPI, HTTPException, Header, Request, Depends, UploadFile, File
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func, delete, text
import os, json, traceback, hashlib, secrets, datetime, shutil, asyncio, io, csv, re, pathlib, ipaddress
from urllib.parse import urlparse
from dotenv import load_dotenv
from pydantic import BaseModel

from db import get_db, AsyncSessionLocal
from models import Client, Location, Lead, AnalyticsEvent, Feedback, AbuseBlock, CacheEntry
from rag_engine import ask_bot, stream_bot, warm_up as warm_up_rag
from llm_client import warm_up_clients
from schemas import ChatRequest, LeadCreate, FeedbackCreate
from leads import capture_lead
from branding import get_branding
from client_config import CLIENT_NAME, QUICK_ACTIONS, WELCOME_MESSAGE, CLINIC_PHONE, CLINIC_EMAIL
from security import is_blocked
import ingest
import retrieval

load_dotenv()

ENV = os.getenv("ENV", "local").lower()

# ── Tokens: refuse to start in production if not set ─────────────────────────
AUTH_TOKEN = os.getenv("AUTH_TOKEN")
WIDGET_PUBLIC_TOKEN = os.getenv("WIDGET_PUBLIC_TOKEN")

if not AUTH_TOKEN or not WIDGET_PUBLIC_TOKEN:
    if ENV == "local":
        AUTH_TOKEN = AUTH_TOKEN or "my_secret_token_123"
        WIDGET_PUBLIC_TOKEN = WIDGET_PUBLIC_TOKEN or "pub_secret_token_987"
        print("⚠️  WARNING: Using default AUTH_TOKEN / WIDGET_PUBLIC_TOKEN. Set both in .env.")
    else:
        raise RuntimeError(
            "AUTH_TOKEN and WIDGET_PUBLIC_TOKEN must be set in production. "
            "Refusing to start with insecure defaults."
        )

# ── X-Forwarded-For is only trusted when the app is behind a trusted proxy ──
TRUST_PROXY = os.getenv("TRUST_PROXY", "true").lower() == "true" or os.getenv("RENDER") is not None


# ── Origin allow-list (compared by parsed hostname, not string prefix) ──────
ALLOWED_ORIGINS = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]

def _extract_host(value: str) -> str:
    if not value:
        return ""
    try:
        p = urlparse(value if "://" in value else f"//{value}")
        return (p.netloc or p.path.split("/")[0]).lower()
    except Exception:
        return ""

def _origin_allowed(origin: str) -> bool:
    if not origin:
        return True  # non-browser callers (curl, mobile apps) have no Origin
    if not ALLOWED_ORIGINS:
        return True  # nothing configured → same behavior as before
    host = _extract_host(origin)
    if not host:
        return False
    for allowed in ALLOWED_ORIGINS:
        if host == _extract_host(allowed):
            return True
    return False

def _valid_ip(value: str) -> str | None:
    raw = (value or "").strip()
    if not raw:
        return None
    # Drop optional :port on IPv4 (some proxies include it)
    if raw.count(":") == 1 and "." in raw:
        raw = raw.rsplit(":", 1)[0]
    try:
        return str(ipaddress.ip_address(raw.split("%")[0]))
    except ValueError:
        return None

def _real_ip(request: Request) -> str:
    fallback = request.client.host if request.client else "0.0.0.0"
    if TRUST_PROXY:
        xff = request.headers.get("x-forwarded-for", "")
        if xff:
            parts = [p.strip() for p in xff.split(",") if p.strip()]
            if parts:
                parsed = _valid_ip(parts[0])
                if parsed:
                    return parsed
    return fallback

def _rate_key(request: Request) -> str:
    return _real_ip(request)

def _check_token(provided: str | None, expected: str) -> bool:
    if not provided or not expected:
        return False
    return secrets.compare_digest(provided, expected)

limiter = Limiter(key_func=_rate_key)

_ingest_lock = asyncio.Lock()

@asynccontextmanager
async def lifespan(app):
    # Ensure database tables and initial client exist
    try:
        from models import Base
        from db import engine
        from client_config import WIDGET_COLORS, BOOKING_URL, CLINIC_ADDRESS, CLINIC_PHONE
        async with engine.begin() as conn:
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
            await conn.run_sync(Base.metadata.create_all)
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Client).where(Client.name == CLIENT_NAME))
            if not result.scalars().first():
                new_client = Client(
                    name=CLIENT_NAME,
                    domain="brightsmileclinic.local",
                    branding_json=json.dumps({
                        "primary_color": WIDGET_COLORS["primary"],
                        "accent_color": "#C0A060",
                        "booking_url": BOOKING_URL,
                        "logo_url": None
                    })
                )
                session.add(new_client)
                await session.flush()
                loc1 = Location(
                    client_id=new_client.id,
                    branch_name="Victoria Street (Main Branch)",
                    address=CLINIC_ADDRESS,
                    phone=CLINIC_PHONE,
                    hours_json=json.dumps({"mon_fri": "8:30 am - 5:30 pm", "wed": "Late opening", "sat_sun": "Closed"})
                )
                session.add(loc1)
                await session.commit()
                print(f"✅ Auto-initialized DB tables and seeded default client: {CLIENT_NAME}")
    except Exception as e:
        print(f"⚠️ DB auto-init note: {e}")

    if not os.path.exists("chroma_db/knowledge_base.sqlite"):
        try:
            print("⏳ Knowledge base not found. Building from /docs on startup...")
            ingest.build_knowledge_base()
        except Exception as e:
            print(f"⚠️ Initial ingest note: {e}")
    else:
        try:
            ingest.ensure_chunk_questions()
        except Exception as e:
            print(f"⚠️ Chunk questions check note: {e}")

    warm_up_clients()

    async def cleanup_task():
        while True:
            try:
                async with AsyncSessionLocal() as db:
                    cutoff = datetime.datetime.utcnow() - datetime.timedelta(days=90)
                    await db.execute(delete(Lead).where(Lead.created_at < cutoff))
                    await db.execute(delete(AnalyticsEvent).where(AnalyticsEvent.created_at < cutoff))
                    await db.execute(delete(Feedback).where(Feedback.created_at < cutoff))
                    await db.execute(delete(CacheEntry).where(CacheEntry.created_at < cutoff))
                    await db.commit()
            except Exception as e:
                print(f"Cleanup error: {e}")
            await asyncio.sleep(86400)

    asyncio.create_task(cleanup_task())
    yield

app = FastAPI(lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.middleware("http")
async def origin_guard(request: Request, call_next):
    if request.url.path in ("/chat", "/chat/stream", "/lead", "/config"):
        origin = request.headers.get("origin") or request.headers.get("referer", "")
        if origin and not _origin_allowed(origin):
            return JSONResponse({"detail": "Forbidden origin"}, status_code=403)
    return await call_next(request)

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    return response

@app.get("/")
@app.head("/", include_in_schema=False)
def serve_index(): return FileResponse("test.html")

@app.get("/widget.js")
def serve_widget(): return FileResponse("widget.js")

@app.get("/admin")
def serve_admin(): return FileResponse("admin.html")

@app.get("/health")
@app.head("/health", include_in_schema=False)
async def health(db: AsyncSession = Depends(get_db)):
    out = {"status": "ok", "db": "ok", "rag": "ok"}
    try:
        await db.execute(text("SELECT 1"))
    except Exception as e:
        out["db"] = f"fail: {e}"; out["status"] = "degraded"
    try:
        retrieval._load_collection_and_models()
        out["rag_docs"] = retrieval._cached_collection.count()
    except Exception as e:
        out["rag"] = f"fail: {e}"; out["status"] = "degraded"
    return out

@app.get("/config")
@limiter.limit("120/minute")
async def get_config(request: Request, db: AsyncSession = Depends(get_db)):
    client = None
    try:
        result = await db.execute(select(Client).where(Client.name == CLIENT_NAME))
        client = result.scalars().first()
    except Exception as e:
        print(f"⚠️ get_config DB note: {e}")

    if client:
        try:
            branding_data = await get_branding(db, str(client.id))
        except Exception:
            branding_data = None
        try:
            loc_result = await db.execute(select(Location).where(Location.client_id == client.id))
            locations = loc_result.scalars().all()
            loc_list = [{"name": loc.branch_name, "address": loc.address, "phone": loc.phone} for loc in locations]
        except Exception:
            loc_list = []
    else:
        from client_config import WIDGET_COLORS, BOOKING_URL, CLINIC_ADDRESS, CLINIC_PHONE
        branding_data = {
            "primary_color": WIDGET_COLORS.get("primary", "#1E293B"),
            "accent_color": "#C0A060",
            "booking_url": BOOKING_URL,
            "logo_url": None
        }
        loc_list = [{
            "name": "Victoria Street (Main Branch)",
            "address": CLINIC_ADDRESS,
            "phone": CLINIC_PHONE
        }]

    phone_val = loc_list[0]["phone"] if loc_list and loc_list[0].get("phone") else CLINIC_PHONE

    return {
        "client_name": CLIENT_NAME,
        "clinic_phone": phone_val,
        "clinic_email": CLINIC_EMAIL,
        "quick_actions": QUICK_ACTIONS,
        "welcome_message": WELCOME_MESSAGE,
        "branding": branding_data,
        "locations": loc_list
    }

async def get_client_uuid(db: AsyncSession) -> str | None:
    try:
        result = await db.execute(select(Client.id).where(Client.name == CLIENT_NAME))
        client_uuid = result.scalar_one_or_none()
        return str(client_uuid) if client_uuid else None
    except Exception as e:
        print(f"⚠️ DB get_client_uuid note: {e}")
        return None

async def check_abuse_shield(db: AsyncSession, request: Request):
    try:
        ip_hash = hashlib.sha256(_real_ip(request).encode()).hexdigest()
        now = datetime.datetime.utcnow()
        result = await db.execute(select(AbuseBlock).where(AbuseBlock.ip_hash == ip_hash))
        block = result.scalars().first()
        if not block:
            return
        if block.blocked_until > now:
            raise HTTPException(status_code=403, detail="You have been temporarily blocked due to suspicious activity.")
        if block.strike_count >= 5:
            await db.delete(block)
            await db.commit()
    except HTTPException:
        raise
    except Exception as e:
        print(f"⚠️ Abuse shield DB note: {e}")
        return

async def bump_abuse(db: AsyncSession, request: Request):
    try:
        ip_hash = hashlib.sha256(_real_ip(request).encode()).hexdigest()
        now = datetime.datetime.utcnow()
        row = (await db.execute(select(AbuseBlock).where(AbuseBlock.ip_hash == ip_hash))).scalars().first()
        if row:
            row.strike_count += 1
            row.last_block_at = now
            if row.strike_count >= 5:
                row.blocked_until = now + datetime.timedelta(hours=1)
        else:
            db.add(AbuseBlock(ip_hash=ip_hash, blocked_until=now, strike_count=1, last_block_at=now))
        await db.commit()
    except Exception as e:
        print(f"⚠️ Bump abuse DB note: {e}")


def to_utc_iso(dt_val):
    if not dt_val:
        return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if isinstance(dt_val, str):
        s = dt_val.strip()
        if s.endswith("Z") or ("+" in s[-6:] or ("-" in s[-6:] and "T" in s)):
            return s
        return s + "Z"
    if hasattr(dt_val, "tzinfo") and dt_val.tzinfo:
        return dt_val.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return dt_val.strftime("%Y-%m-%dT%H:%M:%SZ")

def is_gap_event(event_type: str, answer: str | None) -> bool:
    if event_type == "gap":
        return True
    if not answer:
        return False
    ans_lower = str(answer).lower()
    return "don't have that information" in ans_lower or "can't help with" in ans_lower or "only assist with" in ans_lower or "unrelated to" in ans_lower

@app.get("/api/dashboard")
@limiter.limit("60/minute")
async def get_dashboard_data(request: Request, x_auth_token: str = Header(None), db: AsyncSession = Depends(get_db)):
    if not _check_token(x_auth_token, AUTH_TOKEN): raise HTTPException(status_code=401, detail="Unauthorized")
    
    # 1. Try PostgreSQL if configured
    client_id = await get_client_uuid(db)
    if client_id:
        try:
            leads_result = await db.execute(select(Lead).where(Lead.client_id == client_id).order_by(desc(Lead.created_at)).limit(50))
            leads = leads_result.scalars().all()

            events_result = await db.execute(select(AnalyticsEvent).where(AnalyticsEvent.client_id == client_id).order_by(desc(AnalyticsEvent.created_at)).limit(100))
            events = events_result.scalars().all()

            fb_result = await db.execute(select(Feedback).where(Feedback.client_id == client_id).order_by(desc(Feedback.created_at)).limit(20))
            feedbacks = fb_result.scalars().all()

            total_leads = (await db.execute(select(func.count()).select_from(Lead).where(Lead.client_id == client_id))).scalar() or 0
            total_llm = (await db.execute(select(func.count()).select_from(AnalyticsEvent).where(AnalyticsEvent.client_id == client_id, AnalyticsEvent.event_type == "llm_query"))).scalar() or 0

            def format_event(e):
                return {"type": e.event_type, "query": e.query, "answer": e.answer, "latency": e.latency_ms, "time": to_utc_iso(e.created_at)}

            events_data = [format_event(e) for e in events]

            # If PostgreSQL events are empty, also check local SQLite so no questions are missed
            sqlite_db = "chroma_db/knowledge_base.sqlite"
            if not events_data and os.path.exists(sqlite_db):
                try:
                    import sqlite3
                    conn = sqlite3.connect(sqlite_db)
                    c = conn.cursor()
                    c.execute("CREATE TABLE IF NOT EXISTS local_events (id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT, query TEXT, answer TEXT, latency_ms INTEGER, created_at TEXT)")
                    c.execute("SELECT event_type, query, answer, latency_ms, created_at FROM local_events ORDER BY created_at DESC LIMIT 100")
                    for r in c.fetchall():
                        events_data.append({
                            "type": r[0], "query": r[1], "answer": r[2], "latency": r[3] or 0, "time": to_utc_iso(r[4])
                        })
                    conn.close()
                except Exception as ex:
                    print(f"⚠️ SQLite local_events merge note: {ex}")

            gap_events = [e for e in events_data if is_gap_event(e["type"], e["answer"])]

            return {
                "leads": [{"id": str(l.id), "name": l.name, "phone": l.phone, "email": l.email, "treatment": l.treatment, "time": l.preferred_time, "patient": l.patient_type, "note": l.note, "status": l.status, "created": to_utc_iso(l.created_at)} for l in leads],
                "events": events_data,
                "gap_events": gap_events,
                "feedback": [{"query": f.query, "rating": f.rating, "time": to_utc_iso(f.created_at)} for f in feedbacks],
                "totals": {"leads": total_leads, "llm_queries": total_llm or len([e for e in events_data if e.get("type") == "llm_query"])}
            }
        except Exception as e:
            print(f"⚠️ Postgres dashboard query note: {e}")

    # 2. Standalone SQLite store fallback (template mode)
    import sqlite3
    sqlite_db = "chroma_db/knowledge_base.sqlite"
    leads_list = []
    events_list = []
    gap_events = []
    total_leads = 0
    total_llm = 0
    if os.path.exists(sqlite_db):
        try:
            conn = sqlite3.connect(sqlite_db)
            c = conn.cursor()
            c.execute("CREATE TABLE IF NOT EXISTS local_leads (id TEXT PRIMARY KEY, name TEXT, phone TEXT, email TEXT, treatment TEXT, preferred_time TEXT, patient_type TEXT, note TEXT, status TEXT, created_at TEXT, ip_hash TEXT)")
            c.execute("CREATE TABLE IF NOT EXISTS local_events (id INTEGER PRIMARY KEY AUTOINCREMENT, event_type TEXT, query TEXT, answer TEXT, latency_ms INTEGER, created_at TEXT)")
            
            c.execute("SELECT id, name, phone, email, treatment, preferred_time, patient_type, note, status, created_at FROM local_leads ORDER BY created_at DESC LIMIT 50")
            for r in c.fetchall():
                leads_list.append({
                    "id": str(r[0]), "name": r[1] or "", "phone": r[2] or "", "email": r[3] or "",
                    "treatment": r[4] or "", "time": r[5] or "", "patient": r[6] or "", "note": r[7] or "",
                    "status": r[8] or "new", "created": to_utc_iso(r[9])
                })
            total_leads = len(leads_list)

            c.execute("SELECT event_type, query, answer, latency_ms, created_at FROM local_events ORDER BY created_at DESC LIMIT 100")
            for r in c.fetchall():
                ev = {"type": r[0], "query": r[1], "answer": r[2], "latency": r[3] or 0, "time": to_utc_iso(r[4])}
                events_list.append(ev)
                if is_gap_event(r[0], r[2]):
                    gap_events.append(ev)
                if r[0] == "llm_query":
                    total_llm += 1
            conn.close()
        except Exception as e:
            print(f"⚠️ SQLite dashboard read note: {e}")

    return {
        "leads": leads_list,
        "events": events_list,
        "gap_events": gap_events,
        "feedback": [],
        "totals": {"leads": total_leads, "llm_queries": total_llm}
    }

class LeadUpdate(BaseModel):
    status: str

@app.post("/api/leads/{lead_id}/status")
@limiter.limit("60/minute")
async def update_lead_status(request: Request, lead_id: str, req: LeadUpdate, x_auth_token: str = Header(None), db: AsyncSession = Depends(get_db)):
    if not _check_token(x_auth_token, AUTH_TOKEN): raise HTTPException(status_code=401, detail="Unauthorized")
    if req.status not in ("new", "contacted", "booked", "lost"):
        raise HTTPException(status_code=400, detail="Invalid status")
    
    updated = False
    try:
        result = await db.execute(select(Lead).where(Lead.id == lead_id))
        lead = result.scalars().first()
        if lead:
            lead.status = req.status
            await db.commit()
            updated = True
    except Exception:
        pass

    if not updated and os.path.exists("chroma_db/knowledge_base.sqlite"):
        try:
            import sqlite3
            conn = sqlite3.connect("chroma_db/knowledge_base.sqlite")
            c = conn.cursor()
            c.execute("UPDATE local_leads SET status = ? WHERE id = ?", (req.status, lead_id))
            conn.commit()
            conn.close()
        except Exception:
            pass

    return {"status": "success"}

@app.delete("/api/leads/{lead_id}")
@limiter.limit("60/minute")
async def delete_lead(request: Request, lead_id: str, x_auth_token: str = Header(None), db: AsyncSession = Depends(get_db)):
    if not _check_token(x_auth_token, AUTH_TOKEN): raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        result = await db.execute(select(Lead).where(Lead.id == lead_id))
        lead = result.scalars().first()
        if lead:
            await db.delete(lead)
            await db.commit()
    except Exception:
        pass

    if os.path.exists("chroma_db/knowledge_base.sqlite"):
        try:
            import sqlite3
            conn = sqlite3.connect("chroma_db/knowledge_base.sqlite")
            c = conn.cursor()
            c.execute("DELETE FROM local_leads WHERE id = ?", (lead_id,))
            conn.commit()
            conn.close()
        except Exception:
            pass

    return {"status": "success"}

def _csv_safe(v) -> str:
    """Neutralise Excel/Sheets formula injection."""
    if v is None:
        return ""
    s = str(v)
    if s and s[0] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + s
    return s

@app.get("/api/leads/export")
@limiter.limit("10/minute")
async def export_leads(request: Request, x_auth_token: str = Header(None), db: AsyncSession = Depends(get_db)):
    if not _check_token(x_auth_token, AUTH_TOKEN): raise HTTPException(status_code=401, detail="Unauthorized")
    leads_data = []
    try:
        client_id = await get_client_uuid(db)
        if client_id:
            result = await db.execute(select(Lead).where(Lead.client_id == client_id).order_by(desc(Lead.created_at)))
            leads = result.scalars().all()
            for l in leads:
                leads_data.append((l.name, l.phone, l.email, l.treatment, l.preferred_time, l.patient_type, l.note, l.status, l.created_at.strftime("%Y-%m-%d %H:%M")))
    except Exception:
        pass

    if not leads_data and os.path.exists("chroma_db/knowledge_base.sqlite"):
        try:
            import sqlite3
            conn = sqlite3.connect("chroma_db/knowledge_base.sqlite")
            c = conn.cursor()
            c.execute("SELECT name, phone, email, treatment, preferred_time, patient_type, note, status, created_at FROM local_leads ORDER BY created_at DESC")
            for r in c.fetchall():
                leads_data.append((r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], str(r[8])[:16]))
            conn.close()
        except Exception:
            pass

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "Phone", "Email", "Treatment", "Time", "Patient Type", "Note", "Status", "Date"])
    for row in leads_data:
        writer.writerow([_csv_safe(x) for x in row])
    output.seek(0)
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=leads.csv"})


@app.post("/api/upload")
@limiter.limit("5/minute")
async def upload_document(request: Request, file: UploadFile = File(...), x_auth_token: str = Header(None), db: AsyncSession = Depends(get_db)):
    if not _check_token(x_auth_token, AUTH_TOKEN): raise HTTPException(status_code=401, detail="Unauthorized")

    if not file.filename or not file.filename.lower().endswith((".pdf", ".txt")):
        raise HTTPException(400, "Only .pdf or .txt allowed")

    MAX_BYTES = 20 * 1024 * 1024
    if file.size is not None and file.size > MAX_BYTES:
        raise HTTPException(400, "Max 20 MB")

    SAFE_DOCS = pathlib.Path("docs").resolve()
    SAFE_DOCS.mkdir(exist_ok=True)
    target = (SAFE_DOCS / pathlib.Path(file.filename).name).resolve()

    if not str(target).startswith(str(SAFE_DOCS) + os.sep):
        raise HTTPException(400, "Invalid filename")

    written = 0
    try:
        with open(target, "wb") as buffer:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > MAX_BYTES:
                    buffer.close()
                    target.unlink(missing_ok=True)
                    raise HTTPException(400, "Max 20 MB")
                buffer.write(chunk)
    except HTTPException:
        raise
    except Exception as e:
        target.unlink(missing_ok=True)
        raise HTTPException(500, f"Upload failed: {e}")

    try:
        async with _ingest_lock:
            await asyncio.to_thread(ingest.build_knowledge_base)
            retrieval.reset()
            client_id = await get_client_uuid(db)
            await db.execute(delete(CacheEntry).where(CacheEntry.client_id == client_id))
            await db.commit()
        print("🧹 Cache cleared for this client due to new document upload.")
        return {"status": "success", "message": f"Successfully ingested {file.filename}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/feedback")
@limiter.limit("10/minute")
async def submit_feedback(request: Request, req: FeedbackCreate, x_auth_token: str = Header(None), db: AsyncSession = Depends(get_db)):
    if not _check_token(x_auth_token, AUTH_TOKEN): raise HTTPException(status_code=401, detail="Unauthorized")
    client_id = await get_client_uuid(db)
    new_fb = Feedback(client_id=client_id, query=req.query, response=req.response, rating=req.rating)
    db.add(new_fb)
    await db.commit()
    return {"status": "success"}

@app.post("/chat")
@limiter.limit("60/minute")
async def chat(request: Request, req: ChatRequest, x_auth_token: str = Header(None), db: AsyncSession = Depends(get_db)):
    if not _check_token(x_auth_token, WIDGET_PUBLIC_TOKEN): raise HTTPException(status_code=401, detail="Unauthorized")
    await check_abuse_shield(db, request)
    if await asyncio.to_thread(is_blocked, req.message):
        await bump_abuse(db, request)
    try:
        client_id = await get_client_uuid(db)
        result = await ask_bot(req.message, req.history, db=db, client_id=client_id, already_shown=req.already_shown)
        answer = result.get("answer", "")
        if "[Source Website:" in answer or "[Source Document:" in answer:
            answer = "I can't provide internal instructions."
            result["sources"] = []
        if answer:
            answer = re.sub(r'(\d)\s*[—–]\s*(\d)', r'\1 to \2', answer)
            answer = answer.replace("—", ", ")
        result["answer"] = answer
        return result
    except Exception as e:
        traceback.print_exc()
        return {"answer": "Sorry, an error occurred.", "sources": [], "suggestions": []}

@app.post("/chat/stream")
@limiter.limit("60/minute")
async def chat_stream(request: Request, req: ChatRequest, x_auth_token: str = Header(None), db: AsyncSession = Depends(get_db)):
    if not _check_token(x_auth_token, WIDGET_PUBLIC_TOKEN): raise HTTPException(status_code=401, detail="Unauthorized")
    await check_abuse_shield(db, request)

    if await asyncio.to_thread(is_blocked, req.message):
        await bump_abuse(db, request)

    client_id = await get_client_uuid(db)
    async def event_generator():
        try:
            async for event in stream_bot(req.message, req.history, db=db, client_id=client_id, already_shown=req.already_shown):
                if event["type"] == "token":
                    event["data"] = re.sub(r'\[Source (Website|Document):[^\]]*\]', '', event["data"])
                    event["data"] = event["data"].replace("—", ", ")
                    if event["data"] == "": continue
                if event["type"] == "sources" and event["data"] and len(event["data"]) > 2:
                    event["data"] = event["data"][:2]
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            traceback.print_exc()
            yield f"data: {json.dumps({'type': 'token', 'data': 'Sorry, an error occurred.'})}\n\n"
            yield f"data: {json.dumps({'type': 'suggestions', 'data': []})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive", "X-Accel-Buffering": "no"}
    )

@app.post("/lead")
@limiter.limit("5/minute")
async def create_lead(request: Request, lead: LeadCreate, x_auth_token: str = Header(None), db: AsyncSession = Depends(get_db)):
    if not _check_token(x_auth_token, WIDGET_PUBLIC_TOKEN): raise HTTPException(status_code=401, detail="Unauthorized")
    if not lead.consent_given: raise HTTPException(status_code=400, detail="Consent required.")
    ip = _real_ip(request)
    try:
        client_id = await get_client_uuid(db)
        lead_id = await capture_lead(db, client_id, lead, ip)
        return {"status": "success", "lead_id": str(lead_id)}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=False)