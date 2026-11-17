import os
import re
import json
import sqlite3
import chromadb
from pypdf import PdfReader

DOCS_DIR = "docs"
DB_DIR = "chroma_db"
COLLECTION_NAME = "client_knowledge"


def chunk_text(text, max_chars=600):
    text = re.sub(r' +', ' ', text).strip()
    paragraphs = re.split(r'\n\s*\n', text)
    chunks = []

    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        if len(p) < max_chars:
            chunks.append(p)
        else:
            sentences = re.split(r'(?<=[.!?]) +', p)
            current_chunk = ""
            for sentence in sentences:
                if len(current_chunk) + len(sentence) < max_chars:
                    current_chunk += sentence + " "
                else:
                    if current_chunk.strip():
                        chunks.append(current_chunk.strip())
                    current_chunk = sentence + " "
            if current_chunk.strip():
                chunks.append(current_chunk.strip())

    return chunks


def sync_clinic_questions():
    """Ensure chunk_questions table in knowledge_base.sqlite has questions from clinic_questions.json."""
    sqlite_path = os.path.join(DB_DIR, "knowledge_base.sqlite")
    json_path = "clinic_questions.json"
    if not os.path.exists(json_path):
        return

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            qs = json.load(f)

        os.makedirs(DB_DIR, exist_ok=True)
        conn = sqlite3.connect(sqlite_path)
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS chunk_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                doc_id TEXT,
                source TEXT,
                question TEXT
            )
        """)
        c.execute("SELECT count(*) FROM chunk_questions")
        count = c.fetchone()[0]
        if count == 0 and qs:
            rows = [(q.get("doc_id", ""), q.get("source", ""), q.get("question", "")) for q in qs]
            c.executemany("INSERT INTO chunk_questions (doc_id, source, question) VALUES (?, ?, ?)", rows)
            conn.commit()
            print(f"✅ Synced {len(rows)} clinic questions to knowledge_base.sqlite")
        conn.close()
    except Exception as e:
        print(f"⚠️ sync_clinic_questions note: {e}")


def build_knowledge_base():
    print("1. Reading manual files in /docs...")

    documents = []
    metadatas = []
    ids = []
    chunk_id = 0

    if os.path.exists(DOCS_DIR):
        files = [f for f in os.listdir(DOCS_DIR) if f.endswith('.pdf') or f.endswith('.txt')]
        if not files:
            print("❌ No data found in docs folder. Aborting to protect existing DB.")
            return

        for filename in files:
            print(f"   📄 Reading {filename}...")
            full_text = ""
            try:
                if filename.endswith('.pdf'):
                    reader = PdfReader(os.path.join(DOCS_DIR, filename))
                    for page in reader.pages:
                        full_text += (page.extract_text() or "") + "\n\n"
                elif filename.endswith('.txt'):
                    with open(os.path.join(DOCS_DIR, filename), 'r', encoding='utf-8') as f:
                        full_text = f.read()
            except Exception as e:
                print(f"   ❌ Failed to read {filename}: {e}. Aborting.")
                return

            for chunk in chunk_text(full_text, max_chars=600):
                if len(chunk.strip()) < 20:
                    continue
                enriched_chunk = f"[Source Document: {filename}]\n{chunk}"
                documents.append(enriched_chunk)
                metadatas.append({"source": filename})
                ids.append(f"doc_{chunk_id}")
                chunk_id += 1

    if not documents:
        print("❌ No text extracted. Aborting to protect existing DB.")
        return

    print(f"2. Successfully read {len(documents)} chunks into memory.")
    print("3. Connecting to ChromaDB and wiping old database...")

    client = chromadb.PersistentClient(path=DB_DIR)
    try:
        client.delete_collection(name=COLLECTION_NAME)
    except Exception:
        pass

    collection = client.create_collection(name=COLLECTION_NAME)

    print("4. Generating embeddings and saving to disk...")
    collection.add(documents=documents, metadatas=metadatas, ids=ids)
    print(f"✅ Success! Database rebuilt with {len(documents)} chunks.")

    sync_clinic_questions()


if __name__ == "__main__":
    build_knowledge_base()
