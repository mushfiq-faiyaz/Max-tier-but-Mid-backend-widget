"""
Storage for leads and analytics events.
Primary: Neon PostgreSQL (when DATABASE_URL is set).
Fallback / Local: SQLite (chroma_db/knowledge_base.sqlite).
Fail-safe: DB errors log warnings and return fallbacks; never crash the app.
"""
import os
import io
import csv
import sqlite3
import datetime
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
SQLITE_DB = os.path.join("chroma_db", "knowledge_base.sqlite")


def _get_pg_conn():
    if not DATABASE_URL:
        return None
    try:
        return psycopg2.connect(DATABASE_URL, connect_timeout=5)
    except Exception as e:
        print(f"⚠️ Postgres connect warning: {e}")
        return None


def _get_sqlite_conn():
    os.makedirs(os.path.dirname(SQLITE_DB), exist_ok=True)
    return sqlite3.connect(SQLITE_DB)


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


def _csv_safe(v) -> str:
    """Neutralise Excel/Sheets formula injection."""
    if v is None:
        return ""
    s = str(v)
    if s and s[0] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + s
    return s


def is_gap_event(event_type: str, answer: str | None) -> bool:
    if event_type == "gap":
        return True
    if not answer:
        return False
    ans_lower = str(answer).lower()
    return (
        "don't have that information" in ans_lower
        or "can't help with" in ans_lower
        or "only assist with" in ans_lower
        or "unrelated to" in ans_lower
        or "not sure about that" in ans_lower
        or "can't provide" in ans_lower
        or "would you like someone from our clinic to call you back" in ans_lower
    )


def init_db():
    """Create tables and indexes in Postgres and SQLite. Idempotent."""
    # 1. SQLite init
    try:
        with _get_sqlite_conn() as s_conn:
            s_cur = s_conn.cursor()
            s_cur.execute("""
                CREATE TABLE IF NOT EXISTS local_leads (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    phone TEXT,
                    email TEXT,
                    treatment TEXT,
                    preferred_time TEXT,
                    patient_type TEXT,
                    note TEXT,
                    status TEXT DEFAULT 'new',
                    created_at TEXT,
                    ip_hash TEXT,
                    consent_given INTEGER DEFAULT 0,
                    consent_at TEXT,
                    consent_version TEXT
                );
            """)
            s_cur.execute("PRAGMA table_info(local_leads);")
            existing_cols = {row[1] for row in s_cur.fetchall()}
            if "consent_given" not in existing_cols:
                s_cur.execute("ALTER TABLE local_leads ADD COLUMN consent_given INTEGER DEFAULT 0;")
            if "consent_at" not in existing_cols:
                s_cur.execute("ALTER TABLE local_leads ADD COLUMN consent_at TEXT;")
            if "consent_version" not in existing_cols:
                s_cur.execute("ALTER TABLE local_leads ADD COLUMN consent_version TEXT;")
            s_cur.execute("""
                CREATE TABLE IF NOT EXISTS local_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT,
                    query TEXT,
                    answer TEXT,
                    latency_ms INTEGER,
                    created_at TEXT
                );
            """)
            s_cur.execute("""
                CREATE TABLE IF NOT EXISTS chunk_questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_id TEXT,
                    source TEXT,
                    question TEXT
                );
            """)
            s_conn.commit()
    except Exception as e:
        print(f"⚠️ SQLite init warning: {e}")

    # 2. Postgres init
    pg = _get_pg_conn()
    if pg:
        try:
            with pg:
                with pg.cursor() as cur:
                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS leads (
                            id SERIAL PRIMARY KEY,
                            clinic_id TEXT NOT NULL,
                            first_name TEXT,
                            contact TEXT,
                            contact_type TEXT,
                            treatment TEXT,
                            notes TEXT,
                            status TEXT NOT NULL DEFAULT 'new',
                            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        );
                    """)
                    cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS name TEXT;")
                    cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS phone TEXT;")
                    cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS email TEXT;")
                    cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS preferred_time TEXT;")
                    cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS patient_type TEXT;")
                    cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS notes TEXT;")
                    cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS consent_given BOOLEAN DEFAULT FALSE;")
                    cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS consent_at TIMESTAMPTZ;")
                    cur.execute("ALTER TABLE leads ADD COLUMN IF NOT EXISTS consent_version TEXT;")
                    cur.execute("CREATE INDEX IF NOT EXISTS idx_leads_clinic_id ON leads(clinic_id);")
                    cur.execute("CREATE INDEX IF NOT EXISTS idx_leads_created_at ON leads(created_at);")

                    cur.execute("""
                        CREATE TABLE IF NOT EXISTS analytics_events (
                            id SERIAL PRIMARY KEY,
                            clinic_id TEXT NOT NULL,
                            event_type TEXT NOT NULL,
                            query TEXT,
                            answer TEXT,
                            latency_ms INTEGER DEFAULT 0,
                            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        );
                    """)
                    cur.execute("CREATE INDEX IF NOT EXISTS idx_events_clinic_id ON analytics_events(clinic_id);")
                    cur.execute("CREATE INDEX IF NOT EXISTS idx_events_created_at ON analytics_events(created_at);")
            pg.close()
            print("✅ Postgres DB initialised")
            return True
        except Exception as e:
            print(f"⚠️ Postgres DB init warning: {e}")
            try:
                pg.close()
            except Exception:
                pass
    return True


def insert_lead(clinic_id, name, contact=None, contact_type=None, treatment=None,
                preferred_time=None, patient_type=None, notes=None, phone=None, email=None,
                consent_given=False, consent_at=None, consent_version=None):
    """
    Insert a lead into Postgres and SQLite fallback.
    Returns dict(id, created_at) on success, or fallback ID.
    """
    display_name = (name or "").strip()[:100]
    phone_clean = (phone or (contact if contact_type == "phone" else "")).strip()[:100]
    email_clean = (email or (contact if contact_type == "email" else "")).strip()[:200]
    contact_val = (contact or phone_clean or email_clean)[:200]
    c_type = contact_type or ("email" if "@" in contact_val else "phone")
    treat = (treatment or "").strip()[:100] or None
    time_val = (preferred_time or "").strip()[:100] or None
    p_type = (patient_type or "").strip()[:100] or None
    note_val = (notes or "").strip()[:500] or None
    c_given = consent_given is True
    c_at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if c_given else None
    c_ver = ((consent_version or "").strip()[:50] or None) if c_given else None

    lead_id = None
    created_at_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Try Postgres
    pg = _get_pg_conn()
    if pg:
        try:
            with pg:
                with pg.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        INSERT INTO leads (
                            clinic_id, first_name, name, contact, contact_type,
                            phone, email, treatment, preferred_time, patient_type, notes,
                            consent_given, consent_at, consent_version, status
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'new')
                        RETURNING id, created_at
                    """, (
                        clinic_id, display_name, display_name, contact_val, c_type,
                        phone_clean, email_clean, treat, time_val, p_type, note_val,
                        c_given, c_at, c_ver
                    ))
                    row = cur.fetchone()
                    if row:
                        lead_id = str(row["id"])
                        created_at_iso = to_utc_iso(row["created_at"])
            pg.close()
        except Exception as e:
            print(f"❌ Postgres insert lead warning: {e}")
            try:
                pg.close()
            except Exception:
                pass

    # Fallback ID if Postgres didn't return one
    if not lead_id:
        import uuid
        lead_id = str(uuid.uuid4())[:8]

    # 2. Always mirror to local SQLite (ensures high availability)
    try:
        with _get_sqlite_conn() as s_conn:
            s_cur = s_conn.cursor()
            s_cur.execute("""
                INSERT OR REPLACE INTO local_leads (
                    id, name, phone, email, treatment,
                    preferred_time, patient_type, note, status, created_at, ip_hash,
                    consent_given, consent_at, consent_version
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'new', ?, '', ?, ?, ?)
            """, (
                lead_id, display_name, phone_clean, email_clean,
                treat, time_val, p_type, note_val, created_at_iso,
                1 if c_given else 0, c_at, c_ver
            ))
            s_conn.commit()
    except Exception as e:
        print(f"⚠️ SQLite mirror lead warning: {e}")

    return {"id": lead_id, "created_at": created_at_iso}


def get_leads(clinic_id):
    """Return list of leads for a clinic, newest first."""
    leads = []
    seen_ids = set()

    # 1. Try Postgres
    pg = _get_pg_conn()
    if pg:
        try:
            with pg:
                with pg.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT id, first_name, name, contact, contact_type,
                               phone, email, treatment, preferred_time, patient_type,
                               notes, consent_given, consent_at, consent_version, status, created_at
                        FROM leads
                        WHERE clinic_id = %s
                        ORDER BY created_at DESC
                        LIMIT 100
                    """, (clinic_id,))
                    rows = cur.fetchall()
                    for r in rows:
                        lid = str(r["id"])
                        seen_ids.add(lid)
                        contact = r["contact"] or ""
                        phone = r["phone"] or (contact if r["contact_type"] == "phone" else "")
                        email = r["email"] or (contact if r["contact_type"] == "email" else "")
                        display_name = r["name"] or r["first_name"] or "Patient Enquiry"

                        leads.append({
                            "id": lid,
                            "name": display_name,
                            "first_name": display_name,
                            "phone": phone,
                            "email": email,
                            "contact": contact or phone or email,
                            "contact_type": r["contact_type"] or ("email" if email else "phone"),
                            "treatment": r["treatment"] or "",
                            "time": r["preferred_time"] or "",
                            "preferred_time": r["preferred_time"] or "",
                            "patient": r["patient_type"] or "",
                            "patient_type": r["patient_type"] or "",
                            "note": r["notes"] or "",
                            "notes": r["notes"] or "",
                            "consent_given": bool(r.get("consent_given")),
                            "consent_at": to_utc_iso(r["consent_at"]) if r.get("consent_at") else "",
                            "consent_version": r.get("consent_version") or "",
                            "status": (r["status"] or "new").lower(),
                            "created": to_utc_iso(r["created_at"]),
                            "created_at": to_utc_iso(r["created_at"]),
                        })
            pg.close()
        except Exception as e:
            print(f"⚠️ Postgres get_leads warning: {e}")
            try:
                pg.close()
            except Exception:
                pass

    # 2. Check local SQLite to merge any local offline leads
    try:
        with _get_sqlite_conn() as s_conn:
            s_cur = s_conn.cursor()
            s_cur.execute("""
                SELECT id, name, phone, email, treatment, preferred_time, patient_type, note, status, created_at,
                       consent_given, consent_at, consent_version
                FROM local_leads
                ORDER BY created_at DESC
                LIMIT 100
            """)
            for r in s_cur.fetchall():
                lid = str(r[0])
                if lid not in seen_ids:
                    seen_ids.add(lid)
                    leads.append({
                        "id": lid,
                        "name": r[1] or "Patient Enquiry",
                        "first_name": r[1] or "Patient Enquiry",
                        "phone": r[2] or "",
                        "email": r[3] or "",
                        "contact": r[2] or r[3] or "",
                        "contact_type": "email" if r[3] and not r[2] else "phone",
                        "treatment": r[4] or "",
                        "time": r[5] or "",
                        "preferred_time": r[5] or "",
                        "patient": r[6] or "",
                        "patient_type": r[6] or "",
                        "note": r[7] or "",
                        "notes": r[7] or "",
                        "consent_given": bool(r[10]),
                        "consent_at": to_utc_iso(r[11]) if r[11] else "",
                        "consent_version": r[12] or "",
                        "status": (r[8] or "new").lower(),
                        "created": to_utc_iso(r[9]),
                        "created_at": to_utc_iso(r[9]),
                    })
    except Exception as e:
        print(f"⚠️ SQLite get_leads warning: {e}")

    # Sort newest first
    leads.sort(key=lambda x: x["created"], reverse=True)
    return leads


def update_lead_status(clinic_id, lead_id, status):
    """Update lead status in Postgres and SQLite."""
    st = status.lower()
    updated = False

    pg = _get_pg_conn()
    if pg:
        try:
            with pg:
                with pg.cursor() as cur:
                    try:
                        int_id = int(lead_id)
                        cur.execute(
                            "UPDATE leads SET status = %s WHERE id = %s AND clinic_id = %s",
                            (st, int_id, clinic_id)
                        )
                        if cur.rowcount > 0:
                            updated = True
                    except ValueError:
                        pass
            pg.close()
        except Exception as e:
            print(f"⚠️ Postgres update status warning: {e}")
            try:
                pg.close()
            except Exception:
                pass

    try:
        with _get_sqlite_conn() as s_conn:
            s_cur = s_conn.cursor()
            s_cur.execute(
                "UPDATE local_leads SET status = ? WHERE id = ?",
                (st, str(lead_id))
            )
            if s_cur.rowcount > 0:
                updated = True
            s_conn.commit()
    except Exception as e:
        print(f"⚠️ SQLite update status warning: {e}")

    return updated


def delete_lead(clinic_id, lead_id):
    """Delete a lead in Postgres and SQLite."""
    deleted = False

    pg = _get_pg_conn()
    if pg:
        try:
            with pg:
                with pg.cursor() as cur:
                    try:
                        int_id = int(lead_id)
                        cur.execute(
                            "DELETE FROM leads WHERE id = %s AND clinic_id = %s",
                            (int_id, clinic_id)
                        )
                        if cur.rowcount > 0:
                            deleted = True
                    except ValueError:
                        pass
            pg.close()
        except Exception as e:
            print(f"⚠️ Postgres delete lead warning: {e}")
            try:
                pg.close()
            except Exception:
                pass

    try:
        with _get_sqlite_conn() as s_conn:
            s_cur = s_conn.cursor()
            s_cur.execute(
                "DELETE FROM local_leads WHERE id = ?",
                (str(lead_id),)
            )
            if s_cur.rowcount > 0:
                deleted = True
            s_conn.commit()
    except Exception as e:
        print(f"⚠️ SQLite delete lead warning: {e}")

    return deleted


def log_event(clinic_id, event_type, query, answer, latency_ms=0):
    """Log a user chat event / gap event. Fail-safe."""
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Postgres
    pg = _get_pg_conn()
    if pg:
        try:
            with pg:
                with pg.cursor() as cur:
                    cur.execute("""
                        INSERT INTO analytics_events (clinic_id, event_type, query, answer, latency_ms, created_at)
                        VALUES (%s, %s, %s, %s, %s, NOW())
                    """, (clinic_id, event_type, (query or "")[:500], (answer or "")[:1500], int(latency_ms)))
            pg.close()
        except Exception as e:
            try:
                pg.close()
            except Exception:
                pass

    # 2. SQLite
    try:
        with _get_sqlite_conn() as s_conn:
            s_cur = s_conn.cursor()
            s_cur.execute("""
                INSERT INTO local_events (event_type, query, answer, latency_ms, created_at)
                VALUES (?, ?, ?, ?, ?)
            """, (event_type, (query or "")[:500], (answer or "")[:1500], int(latency_ms), now_iso))
            s_conn.commit()
    except Exception as e:
        print(f"⚠️ SQLite log event warning: {e}")


def get_events(clinic_id, limit=100):
    """Get all events and gap events for the dashboard."""
    events = []
    seen = set()

    # 1. Postgres
    pg = _get_pg_conn()
    if pg:
        try:
            with pg:
                with pg.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute("""
                        SELECT event_type, query, answer, latency_ms, created_at
                        FROM analytics_events
                        WHERE clinic_id = %s
                        ORDER BY created_at DESC
                        LIMIT %s
                    """, (clinic_id, limit))
                    for r in cur.fetchall():
                        key = (r["query"], str(r["created_at"]))
                        if key not in seen:
                            seen.add(key)
                            events.append({
                                "type": r["event_type"],
                                "query": r["query"] or "",
                                "answer": r["answer"] or "",
                                "latency": r["latency_ms"] or 0,
                                "time": to_utc_iso(r["created_at"])
                            })
            pg.close()
        except Exception:
            try:
                pg.close()
            except Exception:
                pass

    # 2. SQLite
    try:
        with _get_sqlite_conn() as s_conn:
            s_cur = s_conn.cursor()
            s_cur.execute("""
                SELECT event_type, query, answer, latency_ms, created_at
                FROM local_events
                ORDER BY created_at DESC
                LIMIT ?
            """, (limit,))
            for r in s_cur.fetchall():
                key = (r[1], str(r[4]))
                if key not in seen:
                    seen.add(key)
                    events.append({
                        "type": r[0],
                        "query": r[1] or "",
                        "answer": r[2] or "",
                        "latency": r[3] or 0,
                        "time": to_utc_iso(r[4])
                    })
    except Exception:
        pass

    events.sort(key=lambda x: x["time"], reverse=True)
    gap_events = [e for e in events if is_gap_event(e["type"], e["answer"])]
    return events, gap_events


def export_leads_csv(clinic_id):
    """Return leads formatted as CSV bytes."""
    leads = get_leads(clinic_id)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Name", "Phone", "Email", "Treatment", "Time", "Patient Type", "Note",
        "Consent Given", "Consent Time", "Consent Version", "Status", "Date"
    ])

    for l in leads:
        writer.writerow([
            _csv_safe(l.get("name")),
            _csv_safe(l.get("phone")),
            _csv_safe(l.get("email")),
            _csv_safe(l.get("treatment")),
            _csv_safe(l.get("time")),
            _csv_safe(l.get("patient")),
            _csv_safe(l.get("note")),
            _csv_safe("Yes" if l.get("consent_given") else "No"),
            _csv_safe(l.get("consent_at")),
            _csv_safe(l.get("consent_version")),
            _csv_safe(l.get("status")),
            _csv_safe(l.get("created")),
        ])
    output.seek(0)
    return output.getvalue()


def clear_all_chat_history(clinic_id):
    """Delete all saved chat events from Postgres and SQLite."""
    deleted = 0
    pg = _get_pg_conn()
    if pg:
        try:
            with pg:
                with pg.cursor() as cur:
                    cur.execute("DELETE FROM analytics_events WHERE clinic_id = %s", (clinic_id,))
                    deleted += cur.rowcount
            pg.close()
        except Exception as e:
            print(f"⚠️ Postgres clear_all_chat_history warning: {e}")
            try:
                pg.close()
            except Exception:
                pass

    try:
        with _get_sqlite_conn() as s_conn:
            s_cur = s_conn.cursor()
            s_cur.execute("DELETE FROM local_events")
            deleted += s_cur.rowcount
            s_conn.commit()
    except Exception as e:
        print(f"⚠️ SQLite clear_all_chat_history warning: {e}")

    return deleted


def cleanup_old_leads(days=90):
    """Delete leads and chat events older than N days from Postgres and SQLite. Returns count."""
    count = 0
    cutoff_iso = (
        datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=int(days))
    ).strftime("%Y-%m-%dT%H:%M:%SZ")

    pg = _get_pg_conn()
    if pg:
        try:
            with pg:
                with pg.cursor() as cur:
                    cur.execute("DELETE FROM leads WHERE created_at < NOW() - (%s * INTERVAL '1 day')", (int(days),))
                    count += cur.rowcount
                    cur.execute("DELETE FROM analytics_events WHERE created_at < NOW() - (%s * INTERVAL '1 day')", (int(days),))
                    count += cur.rowcount
            pg.close()
        except Exception as e:
            print(f"⚠️ Postgres cleanup_old_leads warning: {e}")
            try:
                pg.close()
            except Exception:
                pass

    try:
        with _get_sqlite_conn() as s_conn:
            s_cur = s_conn.cursor()
            s_cur.execute("DELETE FROM local_leads WHERE created_at IS NOT NULL AND created_at < ?", (cutoff_iso,))
            count += s_cur.rowcount
            s_cur.execute("DELETE FROM local_events WHERE created_at IS NOT NULL AND created_at < ?", (cutoff_iso,))
            count += s_cur.rowcount
            s_conn.commit()
    except Exception as e:
        print(f"⚠️ SQLite cleanup_old_leads warning: {e}")

    return count
