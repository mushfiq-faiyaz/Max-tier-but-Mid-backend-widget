import os, sqlite3, datetime, uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from models import AnalyticsEvent, Client
from client_config import CLIENT_NAME
from db import AsyncSessionLocal

_SQLITE_FILE = "chroma_db/knowledge_base.sqlite"
_pg_last_fail = 0.0

def _log_event_sqlite(event_type: str, query: str, answer: str = None, latency: int = None):
    try:
        os.makedirs(os.path.dirname(_SQLITE_FILE), exist_ok=True)
        conn = sqlite3.connect(_SQLITE_FILE)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS local_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT,
                query TEXT,
                answer TEXT,
                latency_ms INTEGER,
                created_at TEXT
            )
        """)
        now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        cursor.execute("""
            INSERT INTO local_events (event_type, query, answer, latency_ms, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (event_type, query, answer, latency, now_str))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"⚠️ SQLite log error: {e}")

async def log_event(db: AsyncSession, client_id: str, event_type: str, query: str, answer: str = None, latency: int = None):
    global _pg_last_fail
    import asyncio, time
    # 1. Always record in local SQLite as instant safety net (sub-millisecond)
    try:
        await asyncio.to_thread(_log_event_sqlite, event_type, query, answer, latency)
    except Exception as e:
        print(f"⚠️ SQLite log note: {e}")

    # 2. Circuit-breaker for Postgres: don't retry and block if it failed in the last 60s
    if time.time() - _pg_last_fail < 60.0:
        return

    try:
        async with AsyncSessionLocal() as session:
            target_cid = None
            if client_id:
                try:
                    target_cid = uuid.UUID(str(client_id))
                except Exception:
                    target_cid = str(client_id)
            else:
                client_res = await session.execute(select(Client.id).where(Client.name == CLIENT_NAME))
                target_cid = client_res.scalar_one_or_none()

            if target_cid:
                now_utc = datetime.datetime.now(datetime.timezone.utc)
                new_event = AnalyticsEvent(
                    client_id=target_cid,
                    event_type=event_type,
                    query=query,
                    answer=answer,
                    latency_ms=latency,
                    created_at=now_utc
                )
                session.add(new_event)
                await session.commit()
    except Exception as e:
        _pg_last_fail = time.time()
        print(f"⚠️ Postgres log_event circuit-breaker engaged (will retry in 60s): {e}")
