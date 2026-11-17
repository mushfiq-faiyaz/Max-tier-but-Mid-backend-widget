import os
import re
import sys
import json
import sqlite3
import asyncio
import numpy as np
from pathlib import Path

DOCS_DIR = "docs"
DB_DIR = "chroma_db"
DB_FILE = os.path.join(DB_DIR, "knowledge_base.sqlite")
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

async def _generate_chunk_questions_async(doc_id: str, text: str, sem: asyncio.Semaphore) -> tuple:
    async with sem:
        prompt = f"""You are an expert AI for a dental clinic.
Read the following section of clinic documentation and write 2 to 4 realistic, high-value questions that a patient or visitor would ask, which can be FULLY and ACCURATELY answered using ONLY this text.

Documentation section:
{text}

Rules:
1. Every question MUST be directly and completely answerable using ONLY the facts, prices, treatments, or policies in this text.
2. Do NOT write questions whose answer requires information outside this text.
3. Make questions natural, clear, and concise (under 12 words).
4. Output ONLY a valid JSON list of question strings, e.g. ["How much is a new patient checkup?", "What does routine cleaning involve?"].
"""
        for attempt in range(3):
            try:
                from llm_client import call_llm
                res = await call_llm([{"role": "user", "content": prompt}], max_tokens=150)
                res = res.strip()
                if "[" in res and "]" in res:
                    res = res[res.find("["):res.rfind("]")+1]
                questions = json.loads(res)
                if isinstance(questions, list):
                    valid = [q.strip() for q in questions if isinstance(q, str) and len(q.strip()) > 5 and q.strip().endswith("?")]
                    if valid:
                        return doc_id, valid
            except Exception as e:
                err_msg = str(e).lower()
                if "429" in err_msg or "rate limit" in err_msg:
                    await asyncio.sleep(3.0)
                    continue
                print(f"⚠️ Could not generate questions for {doc_id}: {e}")
                break
        return doc_id, []

def generate_questions_for_all_chunks(chunks_data: list) -> dict:
    """chunks_data is list of (doc_id, text, source)"""
    if not chunks_data:
        return {}
    async def _runner():
        sem = asyncio.Semaphore(4)
        tasks = [_generate_chunk_questions_async(doc_id, text, sem) for doc_id, text, _ in chunks_data]
        res = await asyncio.gather(*tasks)
        return {doc_id: qs for doc_id, qs in res}

    try:
        asyncio.get_running_loop()
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor() as pool:
            return pool.submit(lambda: asyncio.run(_runner())).result()
    except RuntimeError:
        return asyncio.run(_runner())

def format_table_to_markdown(table_data):
    if not table_data: return ""
    clean_table = []
    for row in table_data:
        clean_row = []
        for cell in row:
            if cell is None: clean_row.append("")
            else:
                c_str = " ".join(str(cell).replace("\n", " ").split())
                if c_str in ("—", "", "-", "N/A"): c_str = "None"
                clean_row.append(c_str)
        clean_table.append(clean_row)
    
    if not clean_table or not any(clean_table): return ""

    col_count = max(len(r) for r in clean_table)
    for r in clean_table:
        while len(r) < col_count: r.append("")

    col_widths = [max(len(r[c]) for r in clean_table) for c in range(col_count)]
    lines = []
    header = "| " + " | ".join(clean_table[0][c].ljust(col_widths[c]) for c in range(col_count)) + " |"
    sep = "| " + " | ".join("-" * max(3, col_widths[c]) for c in range(col_count)) + " |"
    lines.append(header)
    lines.append(sep)
    for row in clean_table[1:]:
        lines.append("| " + " | ".join(row[c].ljust(col_widths[c]) for c in range(col_count)) + " |")

    return f"\n\n[TABLE EXTRACTED]\n{chr(10).join(lines)}\n\n"

def extract_page_text_with_tables(page):
    tables = page.find_tables()
    if not tables: return page.extract_text() or ""

    sorted_tables = sorted(tables, key=lambda t: t.bbox[1])
    parts, last_bottom = [], 0

    for t in sorted_tables:
        bbox = t.bbox
        if bbox[1] > last_bottom:
            above_crop = page.crop((0, last_bottom, page.width, bbox[1]))
            above_text = above_crop.extract_text()
            if above_text and above_text.strip(): parts.append(above_text.strip())

        t_data = t.extract()
        formatted_t = format_table_to_markdown(t_data)
        if formatted_t.strip(): parts.append(formatted_t.strip())
        last_bottom = max(last_bottom, bbox[3])

    if last_bottom < page.height:
        below_crop = page.crop((0, last_bottom, page.width, page.height))
        below_text = below_crop.extract_text()
        if below_text and below_text.strip(): parts.append(below_text.strip())

    return "\n\n".join(parts)

def chunk_text(text, max_chars=1000, overlap=200):
    # PROTECT TABLES: If it's a table, keep it as one giant chunk.
    if "[TABLE EXTRACTED]" in text and text.strip().startswith("[TABLE EXTRACTED]"):
        return [text]

    chunks = []
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = start + max_chars
        if end >= text_len:
            chunks.append(text[start:].strip())
            break
            
        chunk = text[start:end]
        last_nl = chunk.rfind('\n')
        last_space = chunk.rfind(' ')
        
        # Try to cut at a natural sentence boundary
        if last_nl > start + (max_chars // 2):
            end = start + last_nl
        elif last_space > start + (max_chars // 2):
            end = start + last_space
            
        chunks.append(text[start:end].strip())
        start = end - overlap
        
    return [c for c in chunks if len(c) > 20]

def build_knowledge_base():
    print("1. Reading files in /docs...")
    documents, metadatas, ids = [], [], []
    chunk_id = 0

    if not os.path.exists(DOCS_DIR):
        print(f"❌ Error: '{DOCS_DIR}' folder does not exist.")
        return

    files = [f for f in os.listdir(DOCS_DIR) if f.endswith('.pdf') or f.endswith('.txt')]
    if not files:
        print("❌ No files found. Aborting.")
        return

    pdfplumber_module = None

    for filename in files:
        print(f"   📄 Reading {filename}...")
        full_text = ""
        try:
            if filename.endswith('.pdf'):
                if pdfplumber_module is None:
                    import pdfplumber
                    pdfplumber_module = pdfplumber
                with pdfplumber_module.open(os.path.join(DOCS_DIR, filename)) as pdf:
                    for page in pdf.pages:
                        full_text += extract_page_text_with_tables(page) + "\n\n"
            elif filename.endswith('.txt'):
                with open(os.path.join(DOCS_DIR, filename), 'r', encoding='utf-8') as f:
                    full_text = f.read()
        except Exception as e:
            print(f"   ❌ Failed to read {filename}: {e}. Aborting.")
            return
        
        for chunk in chunk_text(full_text, max_chars=1000, overlap=200):
            enriched_chunk = f"[Source Document: {filename}]\n{chunk}"
            documents.append(enriched_chunk)
            metadatas.append({"source": filename, "page": 1})
            ids.append(f"doc_{chunk_id}")
            chunk_id += 1

    print(f"2. Successfully read {len(documents)} chunks into memory.")
    print("3. Generating embeddings with FastEmbed (ONNX)...")
    
    from fastembed import TextEmbedding
    embedder = TextEmbedding(
        model_name=EMBED_MODEL,
        threads=1,
        extra_session_options={"enable_cpu_mem_arena": False}
    )
    raw_embeddings = list(embedder.embed(documents))
    embeddings = [np.array(e, dtype=np.float32) for e in raw_embeddings]

    print("4. Generating grounded questions for each content chunk with AI...")
    chunks_for_q = [(d_id, txt, m.get("source", "")) for d_id, txt, m in zip(ids, documents, metadatas)]
    questions_map = generate_questions_for_all_chunks(chunks_for_q)

    print("5. Saving to lightweight SQLite vector store...")
    os.makedirs(DB_DIR, exist_ok=True)
    
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            text TEXT NOT NULL,
            source TEXT NOT NULL,
            page INTEGER NOT NULL,
            metadata TEXT NOT NULL,
            embedding BLOB NOT NULL,
            questions TEXT
        )
    """)
    cursor.execute("DELETE FROM documents")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chunk_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id TEXT NOT NULL,
            source TEXT NOT NULL,
            question TEXT NOT NULL
        )
    """)
    cursor.execute("DELETE FROM chunk_questions")

    for doc_id, text, meta, emb in zip(ids, documents, metadatas, embeddings):
        qs = questions_map.get(doc_id, [])
        qs_json = json.dumps(qs)
        cursor.execute(
            "INSERT INTO documents (id, text, source, page, metadata, embedding, questions) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (doc_id, text, meta.get("source", ""), meta.get("page", 1), json.dumps(meta), emb.tobytes(), qs_json)
        )
        for q in qs:
            cursor.execute(
                "INSERT INTO chunk_questions (doc_id, source, question) VALUES (?, ?, ?)",
                (doc_id, meta.get("source", ""), q)
            )

    conn.commit()
    conn.close()

    try:
        import retrieval
        retrieval.reset()
    except Exception:
        pass

    print(f"✅ Success! Database rebuilt with {len(documents)} chunks in {DB_FILE}.")

def ensure_chunk_questions(db_file=DB_FILE):
    """Ensures documents table has pre-generated questions; generates if missing."""
    if not os.path.exists(db_file):
        return
    conn = sqlite3.connect(db_file)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(documents)")
    cols = [c[1] for c in cursor.fetchall()]
    if "questions" not in cols:
        cursor.execute("ALTER TABLE documents ADD COLUMN questions TEXT")
        conn.commit()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chunk_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id TEXT NOT NULL,
            source TEXT NOT NULL,
            question TEXT NOT NULL
        )
    """)
    conn.commit()

    cursor.execute("SELECT id, text, source, questions FROM documents")
    rows = cursor.fetchall()
    missing = []
    for doc_id, text, source, qs in rows:
        if not qs or qs == "[]" or qs == "null":
            missing.append((doc_id, text, source))

    if not missing:
        conn.close()
        return

    print(f"Generating questions for {len(missing)} existing chunks...")
    questions_map = generate_questions_for_all_chunks(missing)
    for doc_id, text, source in missing:
        qs = questions_map.get(doc_id, [])
        if qs:
            cursor.execute("UPDATE documents SET questions = ? WHERE id = ?", (json.dumps(qs), doc_id))
            for q in qs:
                cursor.execute(
                    "INSERT INTO chunk_questions (doc_id, source, question) VALUES (?, ?, ?)",
                    (doc_id, source, q)
                )
    conn.commit()
    conn.close()

    try:
        import retrieval
        retrieval.reset()
    except Exception:
        pass
    print("✅ Chunk questions populated.")

if __name__ == "__main__":
    build_knowledge_base()
