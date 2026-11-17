import os
import re
import json
import sqlite3
import gc
from typing import List, Dict, Any
import numpy as np
from rank_bm25 import BM25Okapi

DB_DIR = "chroma_db"
DB_FILE = os.path.join(DB_DIR, "knowledge_base.sqlite")
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANK_MODEL = "Xenova/ms-marco-MiniLM-L-6-v2"

_cached_embedder = None
_cached_reranker = None
_cached_bm25_index = None
_cached_doc_id_to_record: Dict[str, Dict[str, Any]] = {}
_cached_all_doc_ids: List[str] = []
_cached_embeddings: np.ndarray | None = None
_cached_total_docs = 0
_cached_vocab: set = set()
_cached_staff_names: set = set()

class _CollectionWrapper:
    def count(self) -> int:
        _load_collection_and_models()
        return _cached_total_docs

_cached_collection = _CollectionWrapper()

def _tokenize(text: str) -> List[str]:
    return re.findall(r"\w+", text.lower())

def reset():
    """Call this when the knowledge base is updated to clear stale memory."""
    global _cached_embedder, _cached_reranker
    global _cached_bm25_index, _cached_doc_id_to_record, _cached_all_doc_ids
    global _cached_embeddings, _cached_total_docs, _cached_vocab, _cached_staff_names
    _cached_embedder = None
    _cached_reranker = None
    _cached_bm25_index = None
    _cached_doc_id_to_record = {}
    _cached_all_doc_ids = []
    _cached_embeddings = None
    _cached_total_docs = 0
    _cached_vocab = set()
    _cached_staff_names = set()
    print("🔄 Retrieval cache reset.")

def _get_embedder():
    global _cached_embedder
    if _cached_embedder is None:
        from fastembed import TextEmbedding
        _cached_embedder = TextEmbedding(
            model_name=EMBED_MODEL,
            threads=1,
            extra_session_options={"enable_cpu_mem_arena": False}
        )
    return _cached_embedder

def _get_reranker():
    global _cached_reranker
    if _cached_reranker is None:
        try:
            from fastembed.rerank.cross_encoder import TextCrossEncoder
            _cached_reranker = TextCrossEncoder(
                model_name=RERANK_MODEL,
                threads=1,
                extra_session_options={"enable_cpu_mem_arena": False}
            )
        except Exception as e:
            print(f"⚠️ Failed to load reranker: {e}")
            _cached_reranker = None
    return _cached_reranker

def _load_collection_and_models():
    global _cached_bm25_index, _cached_doc_id_to_record, _cached_all_doc_ids
    global _cached_embeddings, _cached_total_docs, _cached_vocab, _cached_staff_names

    if _cached_all_doc_ids:
        return

    if not os.path.exists(DB_FILE):
        return

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(documents)")
    cols = [c[1] for c in cursor.fetchall()]
    has_questions = "questions" in cols
    if has_questions:
        cursor.execute("SELECT id, text, source, page, metadata, embedding, questions FROM documents")
        rows = cursor.fetchall()
    else:
        cursor.execute("SELECT id, text, source, page, metadata, embedding FROM documents")
        rows = [(r[0], r[1], r[2], r[3], r[4], r[5], None) for r in cursor.fetchall()]
    conn.close()

    _cached_all_doc_ids = []
    _cached_doc_id_to_record = {}
    embeddings_list = []
    tokenized_corpus = []
    _cached_vocab = set()
    _cached_staff_names = {
        "kaushal", "soneji", "shayan", "dadkhah", "gabija",
        "bendoraitiene", "michaela", "briggs", "olivia", "benson",
        "katherine", "fernandes"
    }

    for row in rows:
        doc_id, text, source, page, meta_json, emb_bytes = row[0], row[1], row[2], row[3], row[4], row[5]
        questions_raw = row[6] if len(row) > 6 else None
        qs = []
        if questions_raw:
            try:
                qs = json.loads(questions_raw) if isinstance(questions_raw, str) else list(questions_raw)
            except Exception:
                qs = []
        _cached_all_doc_ids.append(doc_id)
        meta = json.loads(meta_json) if meta_json else {}
        doc_text = text or ""
        _cached_doc_id_to_record[doc_id] = {
            "id": doc_id,
            "text": doc_text,
            "source": source or meta.get("source", "Unknown PDF"),
            "page": page or meta.get("page", 1),
            "metadata": meta,
            "questions": qs
        }
        tokenized_corpus.append(_tokenize(doc_text))
        emb = np.frombuffer(emb_bytes, dtype=np.float32)
        embeddings_list.append(emb)

        # Build vocabulary for typo & entity correction
        for word in re.findall(r"\b[a-zA-Z]{4,}\b", doc_text.lower()):
            _cached_vocab.add(word)

        # Dynamically discover doctor and staff names from documents
        for match in re.findall(r"\b(?:dr|doctor)\s+([a-zA-Z]+)\s+([a-zA-Z]+)\b", doc_text, re.IGNORECASE):
            _cached_staff_names.add(match[0].lower())
            _cached_staff_names.add(match[1].lower())
        for match in re.findall(r"\b([a-zA-Z]+)\s+([a-zA-Z]+)\s*[\(\n]+(?:principal dentist|dentist|hygienist|therapist)", doc_text, re.IGNORECASE):
            _cached_staff_names.add(match[0].lower())
            _cached_staff_names.add(match[1].lower())

    _cached_total_docs = len(_cached_all_doc_ids)

    if tokenized_corpus:
        _cached_bm25_index = BM25Okapi(tokenized_corpus)

    if embeddings_list:
        raw_embs = np.vstack(embeddings_list)
        norms = np.linalg.norm(raw_embs, axis=1, keepdims=True)
        norms[norms == 0] = 1e-10
        _cached_embeddings = raw_embs / norms
    else:
        _cached_embeddings = None

def get_vocab() -> set:
    _load_collection_and_models()
    return _cached_vocab

def get_staff_names() -> set:
    _load_collection_and_models()
    return _cached_staff_names

def vector_search(query: str, k: int = 20) -> List[str]:
    _load_collection_and_models()
    if not _cached_all_doc_ids or _cached_embeddings is None:
        return []

    embedder = _get_embedder()
    q_vec = list(embedder.embed([query]))[0]
    q_vec = np.array(q_vec, dtype=np.float32)
    norm = np.linalg.norm(q_vec)
    if norm > 0:
        q_vec = q_vec / norm

    scores = np.dot(_cached_embeddings, q_vec)
    actual_k = min(k, len(scores))
    ranked_indices = np.argsort(-scores)[:actual_k]
    return [_cached_all_doc_ids[idx] for idx in ranked_indices]

def bm25_search(query: str, k: int = 20) -> List[str]:
    _load_collection_and_models()
    if _cached_bm25_index is None or not _cached_all_doc_ids:
        return []
    query_tokens = _tokenize(query)
    if not query_tokens:
        return _cached_all_doc_ids[:k]
    scores = _cached_bm25_index.get_scores(query_tokens)
    ranked_indices = sorted(range(len(scores)), key=lambda idx: scores[idx], reverse=True)
    return [_cached_all_doc_ids[idx] for idx in ranked_indices[:k]]

def rrf(vector_ids: List[str], bm25_ids: List[str], k: int = 60) -> List[str]:
    scores: Dict[str, float] = {}
    for rank, doc_id in enumerate(vector_ids, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + (1.0 / (k + rank))
    for rank, doc_id in enumerate(bm25_ids, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + (1.0 / (k + rank))
    return sorted(scores.keys(), key=lambda doc_id: scores[doc_id], reverse=True)

def hybrid_search(query: str, k: int = 20) -> List[str]:
    vec_ids = vector_search(query, k=k)
    bm25_ids = bm25_search(query, k=k)
    return rrf(vec_ids, bm25_ids, k=60)

def retrieve(query: str, top_k: int = 6) -> List[Dict[str, Any]]:
    _load_collection_and_models()
    if not _cached_all_doc_ids:
        return []

    candidate_k = min(len(_cached_all_doc_ids), max(8, top_k * 2))
    candidate_ids = hybrid_search(query, k=candidate_k)
    if not candidate_ids:
        return []

    doc_texts = []
    valid_ids = []
    for d_id in candidate_ids:
        record = _cached_doc_id_to_record.get(d_id)
        if record:
            doc_texts.append(record["text"])
            valid_ids.append(d_id)

    if not doc_texts:
        return []

    reranker = _get_reranker()
    if reranker is None:
        final_ids = valid_ids[:top_k]
        score_map = {d_id: 0.0 for d_id in final_ids}
    else:
        try:
            scores = list(reranker.rerank(query, doc_texts, batch_size=4))
            score_map = {doc_id: float(sc) for doc_id, sc in zip(valid_ids, scores)}
            final_ids = sorted(valid_ids, key=lambda d_id: score_map[d_id], reverse=True)[:top_k]
        except Exception as e:
            print(f"⚠️ Reranker error: {e}")
            final_ids = valid_ids[:top_k]
            score_map = {d_id: 0.0 for d_id in final_ids}

    results = []
    for doc_id in final_ids:
        record = _cached_doc_id_to_record.get(doc_id)
        if not record: continue
        meta = record.get("metadata", {})
        results.append({
            "id": doc_id,
            "text": record.get("text", ""),
            "source": record.get("source", meta.get("source", "Unknown PDF")),
            "page": record.get("page", meta.get("page", 1)),
            "score": score_map.get(doc_id, 0.0),
            "questions": record.get("questions", [])
        })
    return results

def get_questions_for_chunks(doc_ids: List[str]) -> List[str]:
    _load_collection_and_models()
    questions = []
    for d_id in doc_ids:
        rec = _cached_doc_id_to_record.get(d_id)
        if rec and rec.get("questions"):
            for q in rec["questions"]:
                if q not in questions:
                    questions.append(q)
    return questions

def get_all_stored_questions() -> List[Dict[str, Any]]:
    _load_collection_and_models()
    out = []
    for d_id, rec in _cached_doc_id_to_record.items():
        if rec and rec.get("questions"):
            for q in rec["questions"]:
                out.append({"doc_id": d_id, "source": rec.get("source"), "question": q})
    return out
