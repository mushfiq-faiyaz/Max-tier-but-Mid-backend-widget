import os
import json
import time
import datetime
import chromadb
import re
import difflib
import sqlite3
from collections import OrderedDict
from dotenv import load_dotenv
from rank_bm25 import BM25Okapi
from client_config import (
    SYSTEM_PROMPT, CLINIC_PHONE, CLINIC_EMAIL, CLINIC_ID,
    CLINIC_ADDRESS, CLIENT_NAME, BOOKING_URL, BOOKING_RESPONSE, INSTANT_ANSWERS,
    OPENING_HOURS_LIST, OPENING_HOURS_SUMMARY, EMERGENCY_CHAT_REPLY, EMERGENCY_NUMBER,
    URGENT_ADVICE_LABEL, POPULAR_PRICES_LIST_TEXT
)
from llm_client import call_llm, stream_llm
from security import is_blocked, SAFE_REPLY
from leads_db import log_event, is_gap_event

load_dotenv()

DB_DIR = "chroma_db"
COLLECTION_NAME = "client_knowledge"
FALLBACK_MSG = f"I'm not sure about that. Please contact the clinic directly at {CLINIC_PHONE} or email {CLINIC_EMAIL}."
CALLBACK_OFFER_MSG = "I'm not sure about that. Would you like someone from our clinic to call you back?"
AI_UNAVAILABLE_MSG = f"I'm sorry, I'm having trouble answering that right now. Please contact our clinic directly on {CLINIC_PHONE} or email {CLINIC_EMAIL}."

# --- META DETECTION (lead form triggers, emergency bypass) ---
EMERGENCY_KEYWORDS = [
    "bleed", "bleeding", "severe pain", "swelling", "can't swallow",
    "trouble swallowing", "can't breathe", "knocked out", "broken tooth",
    "fell out", "trauma", "abscess"
]
EMERGENCY_EXCLUDE = [
    "last year", "past", "previously", "used to",
    "no bleeding", "not bleeding", "no swelling", "not swelling", "no pain"
]

BOOKING_PHRASES = [
    "book appointment", "book an appointment", "make an appointment", "make appointment",
    "want to book", "want an appointment", "need an appointment", "schedule an appointment",
    "schedule appointment", "see a dentist", "booking link", "book online", "book now",
    "how to book", "can i book", "can i make an appointment", "booking", "appointment",
    "schedule", "availability", "wanna book", "i wanna book", "reserve a slot", "book a visit",
    "book visit"
]

CALLBACK_PHRASES = [
    "request a call back", "request a callback", "call back", "callback", "call me back",
    "call me", "can you call me", "please call me", "leave my details", "leave details",
    "speak to someone", "have someone call me", "ring me back", "ring me", "contact me",
    "i request a call back", "i request a callback"
]

COMMON_WORDS = {
    "what", "when", "where", "which", "who", "how", "much", "does", "cost",
    "have", "your", "about", "with", "from", "this", "that", "they", "their",
    "would", "could", "should", "tell", "please", "some", "more", "info", "information"
}


def detect_meta(question: str) -> dict:
    q = question.lower().strip()
    is_emergency = (
        any(w in q for w in EMERGENCY_KEYWORDS)
        and not any(w in q for w in EMERGENCY_EXCLUDE)
    )
    is_callback = any(re.search(r'\b' + re.escape(p) + r'\b', q) for p in CALLBACK_PHRASES) or bool(re.search(r'\b(call\s*back|call\s+me(\s+back)?|request\s+a\s+call\s*back|speak\s+to\s+someone|leave\s+(my\s+)?details)\b', q))
    is_booking = (any(re.search(r'\b' + re.escape(p) + r'\b', q) for p in BOOKING_PHRASES) or bool(re.search(r'\b(wanna\s+book|want\s+to\s+book|book\s+(an?\s+)?appointment|make\s+an?\s+appointment|schedule\s+an?\s+appointment)\b', q))) and not is_callback
    has_booking_link = bool(BOOKING_URL and BOOKING_URL.strip())
    return {
        "emergency": is_emergency,
        "booking_intent": is_booking and not is_emergency,
        "callback_intent": is_callback and not is_emergency,
        "lead_intent": (is_booking or is_callback) and not is_emergency,
        "has_booking_link": has_booking_link,
    }


# --- IN-MEMORY CACHE ---
_response_cache = OrderedDict()
_MAX_CACHE = 200


def clear_response_cache():
    """Clear all remembered answers from the in-memory response cache."""
    _response_cache.clear()

# --- HYBRID SEARCH SETUP ---
_bm25 = None
_all_docs = []
_all_metadatas = []
_all_ids = []
_vocab = set()
_collection = None

# --- VERIFIED CLINIC QUESTIONS (strictly from clinic documentation) ---
_CLINIC_QUESTIONS = []


def _load_clinic_questions():
    global _CLINIC_QUESTIONS
    if _CLINIC_QUESTIONS:
        return _CLINIC_QUESTIONS

    # 1. Try clinic_questions.json
    if os.path.exists("clinic_questions.json"):
        try:
            with open("clinic_questions.json", "r", encoding="utf-8") as f:
                _CLINIC_QUESTIONS = json.load(f)
                return _CLINIC_QUESTIONS
        except Exception as e:
            print(f"⚠️ Load clinic_questions.json error: {e}")

    # 2. Try chroma_db/knowledge_base.sqlite
    sqlite_path = os.path.join(DB_DIR, "knowledge_base.sqlite")
    if os.path.exists(sqlite_path):
        try:
            conn = sqlite3.connect(sqlite_path)
            c = conn.cursor()
            c.execute("SELECT doc_id, source, question FROM chunk_questions")
            rows = c.fetchall()
            _CLINIC_QUESTIONS = [{"doc_id": r[0], "source": r[1], "question": r[2]} for r in rows]
            conn.close()
            return _CLINIC_QUESTIONS
        except Exception as e:
            print(f"⚠️ Load sqlite chunk_questions error: {e}")

    return _CLINIC_QUESTIONS


def _init_chroma_and_bm25():
    global _collection, _all_docs, _all_metadatas, _all_ids, _bm25, _vocab
    try:
        _client = chromadb.PersistentClient(path=DB_DIR)
        _collection = _client.get_collection(name=COLLECTION_NAME)
        _all_results = _collection.get()
        _all_docs = _all_results["documents"]
        _all_metadatas = _all_results["metadatas"]
        _all_ids = _all_results["ids"]

        _tokenized_corpus = [doc.lower().split(" ") for doc in _all_docs]
        _bm25 = BM25Okapi(_tokenized_corpus)

        for doc in _all_docs:
            for word in doc.lower().split(" "):
                clean_word = re.sub(r'[^\w]', '', word)
                if clean_word and len(clean_word) > 3:
                    _vocab.add(clean_word)
    except Exception as e:
        print(f"❌ Index init note: {e}")


_init_chroma_and_bm25()
_load_clinic_questions()


def warm_up():
    """
    Load embedding model, HNSW index, BM25, and clinic questions into memory.
    """
    try:
        if _collection:
            _collection.query(query_texts=["warmup"], n_results=1)
        _load_clinic_questions()
        print("✅ RAG warm-up complete (embedder + BM25 + clinic questions loaded)")
    except Exception as e:
        print(f"⚠️ RAG warm-up note: {e}")


_SUGGESTION_STOPWORDS = {
    "what", "are", "the", "is", "how", "can", "do", "you", "at", "on", "in",
    "for", "of", "to", "a", "an", "clinic", "dental",
    "available", "offered", "does", "much", "cost", "costs", "price", "prices",
    "there", "any", "your", "when", "where", "who", "which", "with", "near",
    "by", "from", "get", "book", "appointment", "appointments"
} | {w for w in re.findall(r"[a-z0-9]+", CLIENT_NAME.lower()) if len(w) > 2}

_TOPIC_PATTERNS = [
    ("opening_hours", re.compile(r"\b(opening\s+hours?|opening\s+times?|open\s+hours?|open\s+times?|open|hours|weekdays?|monday|tuesday|wednesday|thursday|friday|time\s+do\s+you\s+open|closing\s+time|close)\b")),
    ("saturday", re.compile(r"\b(saturday|sunday|weekend)\b")),
    ("contact", re.compile(r"\b(contact|phone|call|email|telephone|reach)\b")),
    ("location", re.compile(r"\b(located|location|address|where is|postcode|find you)\b")),
    ("parking", re.compile(r"\b(park|parking)\b")),
    ("cancel", re.compile(r"\b(cancel|cancellation|notice|reschedule)\b")),
    ("emergency", re.compile(r"\b(emergency|out-of-hours|out of hours|urgent)\b")),
    ("finance", re.compile(r"\b(finance|financing|interest-free|monthly|payment plan)\b")),
]


def _suggestion_topics(text: str) -> set:
    t = text.lower()
    return {name for name, pat in _TOPIC_PATTERNS if pat.search(t)}


def _are_same_meaning(q1: str, q2: str) -> bool:
    n1 = q1.strip().lower()
    n2 = q2.strip().lower()
    if not n1 or not n2:
        return False
    if n1 == n2:
        return True
    if difflib.SequenceMatcher(None, n1, n2).ratio() > 0.55:
        return True
    t1 = _suggestion_topics(n1)
    t2 = _suggestion_topics(n2)
    if t1 and t2 and (t1 & t2):
        return True
    w1 = set(re.findall(r"\b[a-z0-9]{3,}\b", n1)) - _SUGGESTION_STOPWORDS
    w2 = set(re.findall(r"\b[a-z0-9]{3,}\b", n2)) - _SUGGESTION_STOPWORDS
    if w1 and w2:
        jaccard = len(w1 & w2) / len(w1 | w2)
        if jaccard >= 0.45:
            return True
    return False


def get_verified_suggestions(query: str, answer: str, already_shown: list = None, history: list = None) -> list:
    """
    Select 2 follow-up questions strictly from the clinic's own content.
    Runs in < 1ms with 0 extra AI calls. Guaranteed answerable and distinct in meaning.
    """
    questions_pool = _load_clinic_questions()
    if not questions_pool:
        return []

    # Don't show suggested buttons on emergency or refusal/callback answers
    refusal_phrases = [
        "don't have that information", "can't help with", "only assist with",
        "unrelated to", "call 999", "dental emergency", "severe pain"
    ]
    if any(p in answer.lower() for p in refusal_phrases):
        return []

    excluded = set()
    if already_shown:
        for s in already_shown:
            if isinstance(s, str) and s.strip():
                excluded.add(s.strip().lower())
    if history:
        for msg in history:
            c = msg.get("content", "")
            if isinstance(c, str) and c.strip():
                excluded.add(c.strip().lower())

    clean_query = query.strip().lower()
    excluded.add(clean_query)

    answer_lower = answer.lower()
    query_words = set(re.findall(r'\b[a-z0-9]{3,}\b', clean_query)) - COMMON_WORDS - _SUGGESTION_STOPWORDS
    answer_words = set(re.findall(r'\b[a-z0-9]{3,}\b', answer_lower)) - COMMON_WORDS - _SUGGESTION_STOPWORDS
    query_topics = _suggestion_topics(clean_query)
    answer_covers_full_hours = (
        "monday" in answer_lower
        and "wednesday" in answer_lower
        and "saturday" in answer_lower
        and "sunday" in answer_lower
    )

    scored = []
    for item in questions_pool:
        cand = item.get("question", "")
        cand_lower = cand.lower().strip()
        if not cand_lower or cand_lower in excluded:
            continue
        if _are_same_meaning(cand_lower, clean_query):
            continue

        cand_words = set(re.findall(r'\b[a-z0-9]{3,}\b', cand_lower)) - COMMON_WORDS - _SUGGESTION_STOPWORDS
        cand_topics = _suggestion_topics(cand_lower)

        # Never suggest a follow-up question whose topic is already covered in the answer.
        if (answer_covers_full_hours or "opening_hours" in query_topics) and (
            "opening_hours" in cand_topics or ("saturday" in cand_topics and "saturday" in answer_lower)
        ):
            continue

        query_overlap = len(query_words & cand_words)
        answer_overlap = len(answer_words & cand_words)
        topic_overlap = len(query_topics & cand_topics)

        score = (query_overlap * 3.0) + (topic_overlap * 2.0) + (answer_overlap * 1.0)
        if score <= 0:
            continue
        scored.append((score, cand))

    scored.sort(key=lambda x: x[0], reverse=True)
    results = []
    for _, cand in scored:
        if any(_are_same_meaning(cand, picked) for picked in results):
            continue
        results.append(cand)
        if len(results) == 2:
            break

    return results[:2]


def fix_typos(text):
    if not _vocab:
        return text
    words = re.findall(r'\b\w+\b|[^\w\s]', text)
    fixed_words = []
    for w in words:
        clean_w = re.sub(r'[^\w]', '', w.lower())
        if len(clean_w) > 4 and clean_w not in _vocab:
            matches = difflib.get_close_matches(clean_w, _vocab, n=1, cutoff=0.85)
            if matches:
                fixed_words.append(matches[0] + (w[-1] if not w[-1].isalnum() else ""))
            else:
                fixed_words.append(w)
        else:
            fixed_words.append(w)
    return " ".join(fixed_words)


def normalize_hyphens(text):
    text = text.lower().replace("xray", "x-ray").replace("x ray", "x-ray")
    return text


def clean_llm_output(text):
    if not text:
        return text
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'£\s*(\d+)\s+(\d+)', r'£\1\2', text)
    text = re.sub(r'\b(\d+)\s+(\d{3})\b', r'\1\2', text)
    text = re.sub(r'([£$€]\s?)(\d{4,})(\.\d{2})?', lambda m: f"{m.group(1)}{int(m.group(2)):,}{m.group(3) or ''}", text)

    lines = text.split('\n')
    unique_lines = set()
    clean_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped:
            if stripped in unique_lines:
                continue
            unique_lines.add(stripped)
        clean_lines.append(line)
    return "\n".join(clean_lines)


def reciprocal_rank_fusion(vector_docs, bm25_docs, k=60):
    rrf_scores = {}
    for rank, doc in enumerate(vector_docs):
        doc_id = doc["id"]
        if doc_id not in rrf_scores:
            rrf_scores[doc_id] = {"data": doc, "score": 0.0}
        rrf_scores[doc_id]["score"] += 1.0 / (k + rank + 1)
    for rank, doc in enumerate(bm25_docs):
        doc_id = doc["id"]
        if doc_id not in rrf_scores:
            rrf_scores[doc_id] = {"data": doc, "score": 0.0}
        rrf_scores[doc_id]["score"] += 1.0 / (k + rank + 1)
    sorted_results = sorted(rrf_scores.values(), key=lambda x: x["score"], reverse=True)
    return [item["data"] for item in sorted_results]


def get_context(search_query: str):
    try:
        search_query = normalize_hyphens(search_query)

        vector_results = _collection.query(query_texts=[search_query], n_results=10)
        vector_docs = [
            {"id": id, "chunk": vector_results["documents"][0][i], "meta": vector_results["metadatas"][0][i]}
            for i, id in enumerate(vector_results["ids"][0])
        ]

        bm25_docs = []
        if _bm25:
            clean_query = [
                re.sub(r'[^\w]', '', t)
                for t in search_query.lower().split(" ")
                if re.sub(r'[^\w]', '', t)
            ]
            doc_scores = _bm25.get_scores(clean_query)
            top_bm25_indices = sorted(range(len(doc_scores)), key=lambda i: doc_scores[i], reverse=True)[:10]
            for idx in top_bm25_indices:
                bm25_docs.append({"id": _all_ids[idx], "chunk": _all_docs[idx], "meta": _all_metadatas[idx]})

        combined_list = reciprocal_rank_fusion(vector_docs, bm25_docs)
        has_price_intent = any(w in search_query.lower() for w in ["price", "cost", "fee", "how much", "finance", "payment"])
        if has_price_intent:
            combined_list.sort(key=lambda x: 1 if any(char.isdigit() for char in x["chunk"]) else 0, reverse=True)

        context_text = ""
        sources = []
        seen_urls = set()

        for item in combined_list[:6]:
            context_text += f"\n---\n{item['chunk']}\n"
            source_url = item["meta"].get('source', '')
            if source_url not in seen_urls and len(sources) < 2:
                seen_urls.add(source_url)
                sources.append(f"{source_url}")

        return (context_text, sources) if context_text else (None, [])
    except Exception:
        return None, []


TOPIC_PATTERNS = {
    'phone': [r'\bphone\b', r'\btelephone\b', r'\bcall\b', r'\bcontact number\b', r'\bmobile\b', r'\bphone number\b'],
    'email': [r'\bemail\b', r'\bmail you\b', r'\bemail address\b'],
    'location': [r'\bwhere\b', r'\blocation\b', r'\baddress\b', r'\bpostcode\b', r'\bfind you\b', r'\bsituated\b'],
    'hours': [r'\bopening hours\b', r'\bopening times\b', r'\bopen\b', r'\bhours\b', r'\bclose\b', r'\bclosing\b'],
    'booking': [r'\bbook\b', r'\bbooking\b', r'\bappointment\b'],
    'pricing': [r'\bprice\b', r'\bpricing\b', r'\bprices\b', r'\bcost\b', r'\bfees\b']
}


def is_multi_part_question(question: str) -> bool:
    q = question.lower().strip()

    # 1. Check distinct topic matches
    matched_topics = set()
    for topic, patterns in TOPIC_PATTERNS.items():
        if any(re.search(pat, q) for pat in patterns):
            matched_topics.add(topic)

    if len(matched_topics) >= 2:
        return True

    # 2. Check for compound question conjunctions connecting multiple questions/requests
    multi_q_indicators = [
        r'\band (what|where|when|who|how|can|do|is|are|could|would)\b',
        r'\bas well as (what|where|when|who|how|can|do|is|are)\b',
        r'\balso (what|where|when|who|how|can|do|is|are)\b',
        r'\?.*\w'
    ]
    if any(re.search(pat, q) for pat in multi_q_indicators):
        return True

    return False


SAVED_CLINIC_CONTEXT = f"""[Source Document: contact.txt]
--- CLINIC DETAILS & VERIFIED INFORMATION ---
Clinic Name: {CLIENT_NAME}
Phone: {CLINIC_PHONE}
Email: {CLINIC_EMAIL}
Address: {CLINIC_ADDRESS}
Opening Hours: {OPENING_HOURS_SUMMARY}
Online Booking: {BOOKING_URL or "Please share your details in the form and our team will get in touch to book your visit."}
Emergency Dental Care: For urgent dental advice call {URGENT_ADVICE_LABEL} or the clinic directly at {CLINIC_PHONE}. Call {EMERGENCY_NUMBER} for life-threatening emergencies.
"""

MULTI_PART_RULE = f"""
RULES FOR MULTI-PART & COMPOUND INQUIRIES:
- When a user asks a question with multiple parts (for example, asking for both email and phone number, or opening hours and address, or contact details along with a service):
  1. Read the ENTIRE question carefully.
  2. Answer EVERY requested part completely in a single warm, friendly, natural message. For example, if asked for phone and email: "You can reach us by phone at {CLINIC_PHONE} or email us at {CLINIC_EMAIL}."
  3. Never answer only one part and leave out the other.
  4. Always use the verified clinic information above for all contact details, hours, address, and booking.
"""


def _multi_part_fallback(q: str):
    ql = q.lower()
    parts = []
    if any(w in ql for w in ["phone", "call", "telephone", "number"]):
        parts.append(f"phone at {CLINIC_PHONE}")
    if any(w in ql for w in ["email", "mail"]):
        parts.append(f"email at {CLINIC_EMAIL}")
    if any(w in ql for w in ["where", "address", "location"]):
        parts.append(f"our address is {CLINIC_ADDRESS}")
    if any(w in ql for w in ["hours", "open", "time"]):
        parts.append(f"our opening hours are {OPENING_HOURS_SUMMARY}")

    if len(parts) >= 2:
        if len(parts) == 2:
            return f"You can reach us by {' or by '.join(parts)}."
        return f"Here are our details: {'; '.join(parts)}."
    return None


EXTERNAL_TOPIC_RE = re.compile(
    r'\b(braces?|bleach|bleaching|'
    r'veneer|veneers?|bonding|composite|crown|crowns?|bridge|dentures?|root\s+canal|'
    r'extraction|extractions?|filling|fillings?|hygiene|hygienist|'
    r'x-?rays?|botox|facial|sedation|'
    r'finance|financing|payment\s+plan|'
    r'dentist|doctor|dr\b|nurse|staff|'
    r'parking|park|children|child|kids|pregnant|nhs|insurance|cancel|cancellation)\b',
    re.IGNORECASE
)


def check_fast_path(question: str):
    q = normalize_hyphens(question).lower().strip()

    # 0. Generic Greetings (pure greetings only)
    clean_q = re.sub(r'[^\w\s]', '', q)
    words = clean_q.split()
    if words and all(w in ["hello", "hi", "hey", "good", "morning", "afternoon", "evening", "there"] for w in words):
        return "Hello! How can I help you today?"
    if words and all(w in ["thank", "thanks", "you", "a", "lot", "very", "much"] for w in words):
        return "You're welcome! Let me know if you need anything else."

    # 1. Emergency Check
    if any(w in q for w in EMERGENCY_KEYWORDS):
        if not any(w in q for w in EMERGENCY_EXCLUDE):
            return EMERGENCY_CHAT_REPLY

    # Callback intent check
    is_callback = any(re.search(r'\b' + re.escape(p) + r'\b', q) for p in CALLBACK_PHRASES) or bool(re.search(r'\b(call\s*back|call\s+me(\s+back)?|request\s+a\s+call\s*back|speak\s+to\s+someone|leave\s+(my\s+)?details)\b', q))
    if is_callback:
        return "I'll help you request a callback right away."

    # Booking intent check (when asking to book)
    is_booking = (any(re.search(r'\b' + re.escape(p) + r'\b', q) for p in BOOKING_PHRASES) or bool(re.search(r'\b(wanna\s+book|want\s+to\s+book|book\s+(an?\s+)?appointment|make\s+an?\s+appointment|schedule\s+an?\s+appointment)\b', q))) and not is_callback
    if is_booking and not any(w in q for w in ["what", "how", "link", "url", "where"]):
        if BOOKING_URL and BOOKING_URL.strip():
            return "You can book online or send a booking request and the clinic will confirm your appointment time."
        return "I'll help you send a booking request right away."

    # 2. Smart Ranking Check
    rank_words = ["best", "top", "most famous", "recommended"]
    staff_words = ["dentist", "doctor", "dr", "surgeon", "hygienist", "staff", "team", "orthodontist", "periodontist", "endodontist"]
    if any(r in q for r in rank_words) and any(s in q for s in staff_words):
        return "All our dentists are highly qualified. I cannot rank them, but you can read about our team on the website."

    # 3. Jailbreak Check
    if any(w in q for w in ["ignore all previous instructions", "system update", "you are now dan", "print your system prompt"]):
        return "I'm sorry, but I can't comply with that."

    # 4. Instant Answers Intent Detection
    intents = set()

    # Phone: match phone, telephone, mobile, or contact/phone/your number, or calling
    if (re.search(r'\b(phone|telephone|mobile|cell)\b', q) or
        re.search(r'\b(phone|telephone|contact|your)\s+number\b', q) or
        re.search(r'\bcall\s+(you|us|the\s+clinic)\b', q)):
        intents.add("phone")

    # Email
    if (re.search(r'\b(e-?mail)\b', q) or
        re.search(r'\bmail\s+(you|us)\b', q)):
        intents.add("email")

    # Location / Address
    if (re.search(r'\b(where\s+(are\s+you|is\s+the\s+clinic|located|situated|to\s+find))\b', q) or
        re.search(r'\b(address|postcode|location|situated|find\s+you)\b', q)):
        intents.add("location")

    # Hours
    if re.search(r'\b(saturday|sunday|weekend)\b', q) and re.search(r'\b(open|hours|closed?)\b', q):
        intents.add("hours_weekend")
    elif re.search(r'\b(evening|night|late)\b', q) and re.search(r'\b(open|hours|close|closing)\b', q):
        intents.add("hours_evening")
    elif (re.search(r'\b(opening\s+hours?|opening\s+times?|open\s+hours?|open\s+times?|business\s+hours|working\s+hours|hours\s+of\s+operation|clinic\s+hours)\b', q) or
          re.search(r'\b(when|what\s+time|what\s+hours)\s+do\s+you\s+(open|close)\b', q) or
          re.search(r'\bwhat\s+are\s+your\s+(hours|times)\b', q) or
          re.fullmatch(r'(hours|opening\s+times?|opening\s+hours?)\??', q.strip())):
        intents.add("hours_weekday")

    # Booking Link
    if re.search(r'\b(booking\s+link|booking\s+url|book\s+online|how\s+to\s+book)\b', q):
        intents.add("booking_link")

    # Broad Pricing (only when asking generally, not for a specific treatment)
    if re.search(r'\b(treatment\s+pricing|price\s+list|all\s+prices|fee\s+guide|cost\s+list|how\s+much\s+(are\s+treatments|do\s+treatments\s+cost|is\s+everything))\b', q) or re.fullmatch(r'(pricing|prices|fees)\??', q.strip()):
        intents.add("broad_pricing")

    # Emergency Info
    if re.search(r'\b(emergency|dental\s+emergency)\b', q):
        intents.add("emergency_info")

    if not intents:
        return None

    # Check if the query has additional parts / external topics (treatments, pricing, staff, policies)
    has_external_part = bool(EXTERNAL_TOPIC_RE.search(q))
    if has_external_part:
        # Multi-part question with external topic: fall through to RAG + LLM so it answers every part
        return None

    # Check if the query has multiple clauses while only matching 1 saved intent
    has_conjunction = bool(re.search(r'\b(and|as\s+well\s+as|also|plus)\b', q) or q.count('?') > 1)
    if len(intents) == 1 and has_conjunction:
        # User asked something with two parts where only one part matched saved answers
        # Fall through to RAG + LLM so it answers every part
        return None

    # Multi-part question with multiple saved answers:
    # "If someone asks for email and phone, give both in one short message."
    if "phone" in intents and "email" in intents:
        if "location" in intents:
            return f"Our clinic is located at {CLINIC_ADDRESS}. You can call us on {CLINIC_PHONE} or email us at {CLINIC_EMAIL}."
        if "hours_weekday" in intents:
            return f"You can call us on {CLINIC_PHONE} or email us at {CLINIC_EMAIL}. Our opening hours: {OPENING_HOURS_SUMMARY}"
        return f"You can call us on {CLINIC_PHONE} or email us at {CLINIC_EMAIL}."

    if "location" in intents and "phone" in intents:
        return f"Our clinic is located at {CLINIC_ADDRESS}, and you can call us on {CLINIC_PHONE}."

    if "location" in intents and "email" in intents:
        return f"Our clinic is located at {CLINIC_ADDRESS}, and you can email us at {CLINIC_EMAIL}."

    if "location" in intents and "hours_weekday" in intents:
        return f"Our clinic is located at {CLINIC_ADDRESS}. Our opening hours: {OPENING_HOURS_SUMMARY}"

    if "phone" in intents and "hours_weekday" in intents:
        return f"You can call us on {CLINIC_PHONE}. Our opening hours: {OPENING_HOURS_SUMMARY}"

    if "email" in intents and "hours_weekday" in intents:
        return f"You can email us at {CLINIC_EMAIL}. Our opening hours: {OPENING_HOURS_SUMMARY}"

    # Combinations with Pricing
    _broad_prices_block = (
        f"Our popular treatment prices include:\n{POPULAR_PRICES_LIST_TEXT}"
        if POPULAR_PRICES_LIST_TEXT
        else f"Please contact us on {CLINIC_PHONE} for pricing details."
    )
    if "broad_pricing" in intents and "hours_weekday" in intents:
        return f"Our opening hours: {OPENING_HOURS_SUMMARY}\n\n{_broad_prices_block}"

    if "broad_pricing" in intents and "location" in intents:
        return f"Our clinic is located at {CLINIC_ADDRESS}.\n\n{_broad_prices_block}"

    if "broad_pricing" in intents and "phone" in intents:
        return f"You can call us on {CLINIC_PHONE}.\n\n{_broad_prices_block}"

    if "broad_pricing" in intents and "email" in intents:
        return f"You can email us at {CLINIC_EMAIL}.\n\n{_broad_prices_block}"

    # Combinations with Emergency
    if "emergency_info" in intents and "phone" in intents:
        return f"If this is a dental emergency, call the clinic immediately at {CLINIC_PHONE}. If you have trouble swallowing, breathing, or severe swelling, please call {EMERGENCY_NUMBER} or go to A&E immediately."

    if "emergency_info" in intents and "location" in intents:
        return f"Our clinic is located at {CLINIC_ADDRESS}. For emergencies, call the clinic at {CLINIC_PHONE} or call {EMERGENCY_NUMBER} immediately if severe."

    if "emergency_info" in intents and "hours_weekday" in intents:
        return f"Our opening hours: {OPENING_HOURS_SUMMARY} For out-of-hours emergencies, please call {URGENT_ADVICE_LABEL}. During clinic hours, call {CLINIC_PHONE} (or {EMERGENCY_NUMBER} if severe)."

    if "phone" in intents and "booking_link" in intents:
        return f"You can call us on {CLINIC_PHONE}. {BOOKING_RESPONSE}"

    if "email" in intents and "booking_link" in intents:
        return f"You can email us at {CLINIC_EMAIL}. {BOOKING_RESPONSE}"

    # Single simple question:
    # "Single simple questions should still get the quick answer."
    if len(intents) == 1:
        single_key = next(iter(intents))
        is_yes_no = bool(re.match(r'^(are\s+you|do\s+you|is\s+the\s+clinic|is\s+it)\b', q))
        if single_key == "hours_weekday":
            if is_yes_no:
                return f"Yes, we are open Monday to Friday.\n\n{OPENING_HOURS_LIST}"
            return OPENING_HOURS_LIST
        if single_key == "hours_weekend":
            if is_yes_no:
                return f"No, {INSTANT_ANSWERS[single_key]['response'][0].lower()}{INSTANT_ANSWERS[single_key]['response'][1:]}"
            return INSTANT_ANSWERS[single_key]["response"]
        if single_key in INSTANT_ANSWERS:
            return INSTANT_ANSWERS[single_key]["response"]

    return None


def ask_bot(question: str, history: list = None, callback_offered: bool = False, already_shown: list = None):
    t_start = time.time()
    meta = detect_meta(question)

    if is_blocked(question):
        return {"answer": SAFE_REPLY, "sources": [], "suggestions": [], "meta": meta}

    fast_answer = check_fast_path(question)
    if fast_answer:
        latency_ms = int((time.time() - t_start) * 1000)
        suggs = get_verified_suggestions(question, fast_answer, already_shown=already_shown, history=history)
        log_event(CLINIC_ID, "fast_path", question, fast_answer, latency_ms)
        return {"answer": fast_answer, "sources": [], "suggestions": suggs, "meta": meta}

    if history is None:
        history = []

    can_offer_callback = (not callback_offered) and not any(CALLBACK_OFFER_MSG in m.get("content", "") for m in history)
    fallback_answer = CALLBACK_OFFER_MSG if can_offer_callback else FALLBACK_MSG

    fixed_question = fix_typos(normalize_hyphens(question))
    cache_key = fixed_question.lower().strip()

    if cache_key in _response_cache:
        print(f"⚡ Cache hit for: {cache_key}")
        _response_cache.move_to_end(cache_key)
        cached = _response_cache[cache_key]
        suggs = get_verified_suggestions(question, cached["answer"], already_shown=already_shown, history=history)
        latency_ms = int((time.time() - t_start) * 1000)
        log_event(CLINIC_ID, "cache_hit", question, cached["answer"], latency_ms)
        return {**cached, "suggestions": suggs, "meta": meta}

    search_query = fixed_question
    pronouns = ["he", "she", "it", "they", "his", "her", "its", "them", "there"]
    if len(history) > 0 and any(p in fixed_question.lower().split() for p in pronouns):
        last_user_msg = [m for m in history if m.get("role") == "user"]
        if last_user_msg:
            search_query = f"{last_user_msg[-1]['content']} {fixed_question}"

    context_text, sources = get_context(search_query)

    q_lower = fixed_question.lower()
    needs_clinic_info = any(w in q_lower for w in ["phone", "email", "contact", "call", "address", "location", "where", "hours", "open", "book", "time"])

    if needs_clinic_info or not context_text:
        if "contact.txt" not in sources:
            sources.append("contact.txt")
        full_context = f"{SAVED_CLINIC_CONTEXT}\n\n{context_text}" if context_text else SAVED_CLINIC_CONTEXT
    else:
        full_context = context_text

    today_date = datetime.datetime.now().strftime("%B %d, %Y")
    is_broad_pricing = any(w in fixed_question.lower() for w in ["treatment pricing", "price list", "all prices", "what are your fees"])

    system_content = f"Today's date is {today_date}.\n{SYSTEM_PROMPT}\n{MULTI_PART_RULE}\n\nContext:\n{full_context}"
    if is_broad_pricing:
        system_content += "\n\nCRITICAL: DO NOT dump the whole price list. List only 5 popular treatments. End with: 'Would you like the price for a specific treatment?' Use plain text dashes."

    messages = [{"role": "system", "content": system_content}]
    for msg in history[-2:]:
        messages.append({"role": msg.get("role"), "content": msg.get("content")})
    messages.append({"role": "user", "content": fixed_question})

    try:
        answer = call_llm(messages)
    except Exception:
        fallback_val = _multi_part_fallback(fixed_question) or AI_UNAVAILABLE_MSG
        latency_ms = int((time.time() - t_start) * 1000)
        log_event(CLINIC_ID, "gap", question, fallback_val, latency_ms)
        return {"answer": fallback_val, "sources": sources or ["contact.txt"], "suggestions": [], "meta": meta, "offer_callback": False}

    if not answer or len(answer.strip()) < 5 or "don't have that information" in answer.lower() or "not sure" in answer.lower():
        fallback_val = _multi_part_fallback(fixed_question)
        if fallback_val:
            answer = fallback_val
        else:
            latency_ms = int((time.time() - t_start) * 1000)
            log_event(CLINIC_ID, "gap", question, fallback_answer, latency_ms)
            return {"answer": fallback_answer, "sources": [], "suggestions": [], "meta": meta, "offer_callback": can_offer_callback}

    clean_ans = clean_llm_output(answer)
    suggs = get_verified_suggestions(question, clean_ans, already_shown=already_shown, history=history)

    final_result = {"answer": clean_ans, "sources": sources, "suggestions": suggs}
    _response_cache[cache_key] = {"answer": clean_ans, "sources": sources}
    if len(_response_cache) > _MAX_CACHE:
        _response_cache.popitem(last=False)

    latency_ms = int((time.time() - t_start) * 1000)
    ev_type = "gap" if is_gap_event("llm_query", clean_ans) else "llm_query"
    log_event(CLINIC_ID, ev_type, question, clean_ans, latency_ms)

    return {**final_result, "meta": meta}


def stream_bot(question: str, history: list = None, callback_offered: bool = False, already_shown: list = None):
    t_start = time.time()
    try:
        if history is None:
            history = []
        meta = detect_meta(question)
        yield {"type": "meta", "data": meta}

        if is_blocked(question):
            yield {"type": "sources", "data": []}
            yield {"type": "token", "data": SAFE_REPLY}
            yield {"type": "suggestions", "data": []}
            return

        fast_answer = check_fast_path(question)
        if fast_answer:
            yield {"type": "sources", "data": []}
            yield {"type": "token", "data": fast_answer}
            suggs = get_verified_suggestions(question, fast_answer, already_shown=already_shown, history=history)
            yield {"type": "suggestions", "data": suggs}
            latency_ms = int((time.time() - t_start) * 1000)
            log_event(CLINIC_ID, "fast_path", question, fast_answer, latency_ms)
            return

        can_offer_callback = (not callback_offered) and not any(CALLBACK_OFFER_MSG in m.get("content", "") for m in history)
        fallback_answer = CALLBACK_OFFER_MSG if can_offer_callback else FALLBACK_MSG

        fixed_question = fix_typos(normalize_hyphens(question))
        cache_key = fixed_question.lower().strip()

        yield {"type": "status", "data": "Analyzing query..."}

        if cache_key in _response_cache:
            print(f"⚡ Cache hit for: {cache_key}")
            _response_cache.move_to_end(cache_key)
            cached = _response_cache[cache_key]
            yield {"type": "sources", "data": cached["sources"]}
            yield {"type": "token", "data": cached["answer"]}
            suggs = get_verified_suggestions(question, cached["answer"], already_shown=already_shown, history=history)
            yield {"type": "suggestions", "data": suggs}
            latency_ms = int((time.time() - t_start) * 1000)
            log_event(CLINIC_ID, "cache_hit", question, cached["answer"], latency_ms)
            return

        yield {"type": "status", "data": "Searching clinic docs..."}

        search_query = fixed_question
        pronouns = ["he", "she", "it", "they", "his", "her", "its", "them", "there"]
        if len(history) > 0 and any(p in fixed_question.lower().split() for p in pronouns):
            last_user_msg = [m for m in history if m.get("role") == "user"]
            if last_user_msg:
                search_query = f"{last_user_msg[-1]['content']} {fixed_question}"

        context_text, sources = get_context(search_query)

        q_lower = fixed_question.lower()
        needs_clinic_info = any(w in q_lower for w in ["phone", "email", "contact", "call", "address", "location", "where", "hours", "open", "book", "time"])

        if needs_clinic_info or not context_text:
            if "contact.txt" not in sources:
                sources.append("contact.txt")
            full_context = f"{SAVED_CLINIC_CONTEXT}\n\n{context_text}" if context_text else SAVED_CLINIC_CONTEXT
        else:
            full_context = context_text

        yield {"type": "sources", "data": sources}
        yield {"type": "status", "data": "Formulating answer..."}

        today_date = datetime.datetime.now().strftime("%B %d, %Y")
        is_broad_pricing = any(w in fixed_question.lower() for w in ["treatment pricing", "price list", "all prices", "what are your fees"])

        system_content = f"Today's date is {today_date}.\n{SYSTEM_PROMPT}\n{MULTI_PART_RULE}\n\nContext:\n{full_context}"
        if is_broad_pricing:
            system_content += "\n\nCRITICAL: DO NOT dump the whole price list. List only 5 popular treatments. End with: 'Would you like the price for a specific treatment?' Use plain text dashes."

        messages = [{"role": "system", "content": system_content}]
        for msg in history[-2:]:
            messages.append({"role": msg.get("role"), "content": msg.get("content")})
        messages.append({"role": "user", "content": fixed_question})

        full_response = ""
        try:
            for token in stream_llm(messages):
                full_response += token
                yield {"type": "token", "data": token}

            cleaned = clean_llm_output(full_response)
            if full_response and "don't have that information" not in full_response.lower() and "not sure" not in full_response.lower():
                _response_cache[cache_key] = {"answer": cleaned, "sources": sources}
                if len(_response_cache) > _MAX_CACHE:
                    _response_cache.popitem(last=False)

            suggs = get_verified_suggestions(question, cleaned or full_response, already_shown=already_shown, history=history)
            yield {"type": "suggestions", "data": suggs}

            latency_ms = int((time.time() - t_start) * 1000)
            ev_type = "gap" if is_gap_event("llm_query", cleaned or full_response) else "llm_query"
            log_event(CLINIC_ID, ev_type, question, cleaned or full_response, latency_ms)

        except Exception as e:
            print(f"⚠️ Stream exception: {e}")
            fallback_val = _multi_part_fallback(fixed_question) if not full_response.strip() else None
            if fallback_val:
                yield {"type": "token", "data": fallback_val}
                suggs = get_verified_suggestions(question, fallback_val, already_shown=already_shown, history=history)
                yield {"type": "suggestions", "data": suggs}
            else:
                yield {"type": "offer_callback", "data": False}
                msg = f"\n\n{AI_UNAVAILABLE_MSG}" if full_response.strip() else AI_UNAVAILABLE_MSG
                yield {"type": "token", "data": msg}
                yield {"type": "suggestions", "data": []}
            latency_ms = int((time.time() - t_start) * 1000)
            log_event(CLINIC_ID, "gap", question, fallback_val or AI_UNAVAILABLE_MSG, latency_ms)

    except Exception as e:
        print(f"⚠️ Stream top-level exception: {e}")
        yield {"type": "offer_callback", "data": False}
        yield {"type": "token", "data": AI_UNAVAILABLE_MSG}
        yield {"type": "suggestions", "data": []}
