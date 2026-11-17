import json
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

def _get_cache_embedder():
    from retrieval import _get_embedder
    return _get_embedder()

async def get_cached_response(db: AsyncSession, client_id: str, query_text: str, threshold: float = 0.15) -> dict | None:
    if not db or not client_id:
        return None
    try:
        def _encode():
            embedder = _get_cache_embedder()
            vec = list(embedder.embed([query_text]))[0]
            return vec.tolist() if hasattr(vec, "tolist") else list(vec)
        
        embedding = await asyncio.to_thread(_encode)
        
        query = text("""
            SELECT response_text, sources_json 
            FROM cache_entries 
            WHERE client_id = :client_id 
            AND query_embedding <=> :embedding <= :threshold
            ORDER BY query_embedding <=> :embedding 
            LIMIT 1
        """)
        
        embedding_str = f"[{','.join(map(str, embedding))}]"
        
        result = await db.execute(query, {
            "client_id": client_id, 
            "embedding": embedding_str,
            "threshold": threshold
        })
        row = result.fetchone()
        
        if row:
            print(f"⚡ Semantic Cache HIT! (Distance < {threshold})")
            return {"answer": row[0], "sources": json.loads(row[1])}
        return None
    except Exception as e:
        print(f"⚠️ Cache lookup note: {e}")
        return None

async def save_to_cache(db: AsyncSession, client_id: str, query_text: str, response_text: str, sources: list):
    if not db or not client_id:
        return
    try:
        def _encode():
            embedder = _get_cache_embedder()
            vec = list(embedder.embed([query_text]))[0]
            return vec.tolist() if hasattr(vec, "tolist") else list(vec)
            
        embedding = await asyncio.to_thread(_encode)
        
        query = text("""
            INSERT INTO cache_entries (id, client_id, query_text, query_embedding, response_text, sources_json, created_at)
            VALUES (gen_random_uuid(), :client_id, :query_text, :embedding, :response_text, :sources, NOW())
        """)
        embedding_str = f"[{','.join(map(str, embedding))}]"
        
        await db.execute(query, {
            "client_id": client_id,
            "query_text": query_text,
            "embedding": embedding_str,
            "response_text": response_text,
            "sources": json.dumps(sources)
        })
        await db.commit()
    except Exception as e:
        print(f"⚠️ Cache save note: {e}")
