import hashlib
import hmac
import uuid
import os
import datetime
import asyncio
import sqlite3
from sqlalchemy.ext.asyncio import AsyncSession
from models import Lead
from schemas import LeadCreate
from email_alerts import send_lead_alert

# Dedicated secret for IP hashing. Falls back to AUTH_TOKEN so existing
# deployments keep working without an env change.
_IP_HASH_SALT = (os.getenv("IP_HASH_SALT") or os.getenv("AUTH_TOKEN", "")).encode()
_SQLITE_FILE = "chroma_db/knowledge_base.sqlite"

def _save_lead_sqlite(lead_id: str, lead_data: LeadCreate, ip_hash: str):
    try:
        os.makedirs(os.path.dirname(_SQLITE_FILE), exist_ok=True)
        conn = sqlite3.connect(_SQLITE_FILE)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS local_leads (
                id TEXT PRIMARY KEY,
                name TEXT,
                phone TEXT,
                email TEXT,
                treatment TEXT,
                preferred_time TEXT,
                patient_type TEXT,
                note TEXT,
                status TEXT,
                created_at TEXT,
                ip_hash TEXT
            )
        """)
        now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        cursor.execute("""
            INSERT INTO local_leads (id, name, phone, email, treatment, preferred_time, patient_type, note, status, created_at, ip_hash)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'new', ?, ?)
        """, (str(lead_id), lead_data.name, lead_data.phone, lead_data.email, lead_data.treatment, lead_data.preferred_time, lead_data.patient_type, lead_data.note, now_str, ip_hash))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ SQLite lead save error: {e}")

async def capture_lead(db: AsyncSession, client_id: str, lead_data: LeadCreate, ip_address: str) -> uuid.UUID:
    if not lead_data.consent_given:
        raise ValueError("Cannot capture lead without explicit consent.")

    # Salted HMAC-SHA256 — not reversible by rainbow table
    ip_hash = hmac.new(_IP_HASH_SALT, ip_address.encode(), hashlib.sha256).hexdigest()

    lead_id = uuid.uuid4()
    saved_in_postgres = False
    if db and client_id:
        try:
            new_lead = Lead(
                id=lead_id,
                client_id=client_id,
                name=lead_data.name,
                phone=lead_data.phone,
                email=lead_data.email,
                treatment=lead_data.treatment,
                preferred_time=lead_data.preferred_time,
                patient_type=lead_data.patient_type,
                note=lead_data.note,
                status="new",
                consent_given=True,
                consent_text="I agree to be contacted about my enquiry.",
                ip_hash=ip_hash,
                created_at=datetime.datetime.now(datetime.timezone.utc)
            )
            db.add(new_lead)
            await db.commit()
            saved_in_postgres = True
        except Exception as e:
            print(f"⚠️ Lead DB note: {e}")

    # Fallback to local SQLite if Postgres is unavailable
    if not saved_in_postgres:
        await asyncio.to_thread(_save_lead_sqlite, str(lead_id), lead_data, ip_hash)

    def send_email():
        ok = send_lead_alert(
            os.getenv("LEAD_NOTIFY_EMAIL", "hello@brightsmileclinic.co.uk"),
            {
                "name": lead_data.name,
                "phone": lead_data.phone,
                "email": lead_data.email,
                "treatment": lead_data.treatment,
                "preferred_time": lead_data.preferred_time,
                "patient_type": lead_data.patient_type,
                "note": lead_data.note,
                "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            }
        )
        if not ok:
            print(f"⚠️ Lead email alert note: failed to send")

    asyncio.create_task(asyncio.to_thread(send_email))

    return lead_id