import os
import datetime
import re
import time
import asyncio
import json
import difflib
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from client_config import SYSTEM_PROMPT, CLINIC_PHONE, CLINIC_EMAIL, BOOKING_URL
from models import Location
from llm_client import call_llm, stream_llm
from security import is_blocked, SAFE_REPLY
from cache import get_cached_response, save_to_cache
from analytics import log_event
import retrieval

load_dotenv()

FALLBACK_MSG = f"I don't have that information. Please contact the clinic directly at {CLINIC_PHONE} or email {CLINIC_EMAIL}."

COMMON_ENGLISH_WORDS = {
    "who", "what", "where", "when", "why", "which", "how", "much", "many",
    "does", "have", "offer", "need", "want", "tell", "show", "book", "with",
    "from", "about", "your", "clinic", "there", "their", "they", "them",
    "this", "that", "these", "those", "open", "close", "hours", "cost",
    "price", "fees", "doctor", "dentist", "staff", "team", "please", "thank",
    "thanks", "hello", "good", "morning", "afternoon", "evening", "appointment",
    "visit", "help", "could", "would", "should", "like", "also", "just",
    "some", "more", "most", "very", "only", "best", "well", "time", "days",
    "week", "call", "email", "send", "find", "know", "been", "were", "will",
    "info", "information", "table", "compare", "comparison", "versus", "list",
    "guide", "details", "contact", "address", "phone", "location", "available",
    "can", "you", "are", "is", "for", "and", "the", "give", "look", "make",
    "take", "see", "get", "come", "done", "any", "not", "but"
}

def warm_up():
    try:
        retrieval.retrieve("warmup", top_k=1)
        print("✅ RAG Retrieval Engine warmed up.")
    except Exception as e:
        print(f"⚠️ RAG warm-up failed: {e}")

def fix_typos(text: str) -> str:
    if not text:
        return text
    normalized = text.lower().replace("xray", "x-ray").replace("x ray", "x-ray")
    vocab = retrieval.get_vocab()
    staff_names = retrieval.get_staff_names()

    tokens = re.findall(r"\b\w+\b|[^\w\s]", normalized)
    fixed = []

    for t in tokens:
        clean = t.lower()
        if not clean.isalnum() or len(clean) < 3 or clean in COMMON_ENGLISH_WORDS:
            fixed.append(t)
            continue

        # 1. Staff names exact match
        if clean in staff_names:
            fixed.append(t)
            continue

        # 2. Staff names prefix / half-remembered match (e.g. 'kaush' -> 'kaushal', 'bendor' -> 'bendoraitiene')
        if len(clean) >= 4:
            staff_prefixes = [s for s in staff_names if s.startswith(clean)]
            if staff_prefixes:
                fixed.append(staff_prefixes[0])
                continue

        # 3. Staff names fuzzy match (forgive typos like 'sayan' -> 'shayan', 'koushal' -> 'kaushal')
        staff_matches = difflib.get_close_matches(clean, staff_names, n=1, cutoff=0.70)
        if staff_matches:
            fixed.append(staff_matches[0])
            continue

        # 4. Known corpus vocabulary word
        if clean in vocab:
            fixed.append(t)
            continue

        # 5. General vocabulary fuzzy match (cutoff 0.80)
        if len(clean) > 4:
            matches = difflib.get_close_matches(clean, vocab, n=1, cutoff=0.80)
            if matches:
                fixed.append(matches[0])
                continue

        fixed.append(t)

    # Reconstruct preserving punctuation spacing
    res = ""
    for t in fixed:
        if t in ".,?!:;":
            res = res.rstrip() + t
        elif t == "-":
            res = res.rstrip() + t
        elif res.endswith("-"):
            res += t
        else:
            res += (" " if res else "") + t
    return res or text

def clean_search_query(text: str) -> str:
    clean = text.lower()
    fillers = ["can you make a", "can you show me a", "create a", "generate a", "markdown table", "table", "comparison", "compare", "versus", "vs", "please", "show me", "tell me", "what is", "what are"]
    for word in fillers: clean = clean.replace(word, "")
    return re.sub(r'\s+', ' ', clean).strip() or text

def clean_llm_output(text: str) -> str:
    if not text: return text
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'£\s*(\d+)\s+(\d+)', r'£\1\2', text)
    text = text.replace("Not specified", "Contact Clinic").replace("not specified", "Contact Clinic")
    lines = text.split('\n')
    unique_lines = set()
    clean_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped:
            if stripped in unique_lines: continue
            unique_lines.add(stripped)
        clean_lines.append(line)
    return "\n".join(clean_lines)

def has_keyword(text: str, keyword: str) -> bool:
    return re.search(r'\b' + re.escape(keyword) + r'\b', text) is not None

# ── VERIFIED SUGGESTIONS ENGINE ──────────────────────────────────────────
async def check_can_answer(question: str) -> bool:
    try:
        def _sync_r():
            return retrieval.retrieve(question, top_k=2)
        chunks = await asyncio.to_thread(_sync_r)
        if not chunks:
            return False
        if chunks[0].get("score", -99.0) < -7.0:
            return False
            
        context = "\n".join([c["text"] for c in chunks])
        prompt = f"""You are a strict verification system for a dental clinic AI.
Determine if the Question below can be clearly, directly, and fully answered using ONLY the provided Clinic Context.
If the context has the exact answer, reply 'YES'.
If the context does not contain the answer, or only partially mentions it, reply 'NO'.
Do not guess or assume. Reply ONLY 'YES' or 'NO'.

Question: "{question}"

Clinic Context:
{context[:2500]}
"""
        verdict = await call_llm([{"role": "user", "content": prompt}], max_tokens=10)
        return "YES" in verdict.upper()
    except Exception as e:
        print(f"⚠️ quiet check error for '{question}': {e}")
        return False

async def get_verified_suggestions(query: str, answer: str, retrieved_chunks: list, already_shown: list = None, history: list = None) -> list:
    if not retrieved_chunks:
        return []
        
    refusal_phrases = ["don't have that information", "can only help with questions about", "only assist with questions about", "unrelated to"]
    if any(p in answer.lower() for p in refusal_phrases):
        return []

    excluded = set()
    if already_shown:
        for s in already_shown:
            if isinstance(s, str) and s.strip():
                excluded.add(s.strip().lower())
                excluded.add(re.sub(r'[^\w\s]', '', s.lower()).strip())
    if history:
        for msg in history:
            c = msg.get("content", "")
            if isinstance(c, str) and c.strip():
                excluded.add(c.strip().lower())
                excluded.add(re.sub(r'[^\w\s]', '', c.lower()).strip())
    
    clean_query = query.strip().lower()
    clean_query_alpha = re.sub(r'[^\w\s]', '', clean_query).strip()
    excluded.add(clean_query)
    excluded.add(clean_query_alpha)

    candidate_pool = []
    seen = set()

    for chunk in (retrieved_chunks or []):
        for q in chunk.get("questions", []):
            if not isinstance(q, str):
                continue
            q_clean = q.strip()
            q_lower = q_clean.lower()
            q_alpha = re.sub(r'[^\w\s]', '', q_lower).strip()
            
            if not q_clean or q_lower in excluded or q_alpha in excluded or q_lower in seen:
                continue
                
            if difflib.SequenceMatcher(None, q_lower, clean_query).ratio() > 0.80:
                continue
                
            seen.add(q_lower)
            candidate_pool.append(q_clean)

    if len(candidate_pool) < 4:
        all_stored = retrieval.get_all_stored_questions()
        for q in all_stored:
            if not isinstance(q, str):
                continue
            q_clean = q.strip()
            q_lower = q_clean.lower()
            q_alpha = re.sub(r'[^\w\s]', '', q_lower).strip()
            if not q_clean or q_lower in excluded or q_alpha in excluded or q_lower in seen:
                continue
            if difflib.SequenceMatcher(None, q_lower, clean_query).ratio() > 0.80:
                continue
            seen.add(q_lower)
            candidate_pool.append(q_clean)
            if len(candidate_pool) >= 6:
                break

    if len(candidate_pool) < 2:
        return []

    # Rank candidate questions by topical relevance without blocking on extra sequential LLM calls.
    # All candidates in candidate_pool come directly from verified chunk metadata stored during ingestion.
    query_words = set(re.findall(r'\b\w{3,}\b', clean_query)) - COMMON_ENGLISH_WORDS
    query_is_pricing = any(w in clean_query for w in ["price", "pricing", "cost", "fee", "fees", "how much"])
    
    def score_candidate(cand: str) -> float:
        c_lower = cand.lower()
        cand_words = set(re.findall(r'\b\w{3,}\b', c_lower)) - COMMON_ENGLISH_WORDS
        overlap = len(query_words & cand_words)
        sim = difflib.SequenceMatcher(None, c_lower, clean_query).ratio()
        if sim > 0.65:
            return -100.0
        cand_is_pricing = any(w in c_lower for w in ["price", "pricing", "cost", "fee", "fees", "how much"])
        # If user already asked for prices, offer procedural/alternative follow-up questions
        penalty = 3.5 if (query_is_pricing and cand_is_pricing) else 0.0
        return float(overlap * 2.5 - penalty - sim)

    ranked_pool = [q for q in candidate_pool if score_candidate(q) > -50.0]
    ranked_pool.sort(key=score_candidate, reverse=True)

    # Return top 2 distinct, highly relevant questions
    return ranked_pool[:2]
# ────────────────────────────────────────────────────────────────────────────

async def get_context(search_query: str, is_table: bool = False, db: AsyncSession = None, client_id: str = None):
    try:
        clean_query = clean_search_query(search_query)
        fetch_k = 15 if is_table else 4
        def _sync_retrieve(): return retrieval.retrieve(clean_query, top_k=fetch_k)
        retrieved_chunks = await asyncio.to_thread(_sync_retrieve)
        
        context_text = ""
        sources = []
        seen_urls = set()

        if retrieved_chunks:
            best_score = retrieved_chunks[0].get("score", 0.0)
            if best_score < -10.8:
                print(f"⚠️ Anti-Hallucination triggered. Best score: {best_score}")
                retrieved_chunks = []

            for item in retrieved_chunks:
                context_text += f"\n---\n{item['text']}\n"
                source_label = f"{item['source']} (Page {item['page']})"
                if source_label not in seen_urls and len(sources) < 2:
                    seen_urls.add(source_label)
                    sources.append(source_label)

        if db and client_id:
            try:
                loc_result = await db.execute(select(Location).where(Location.client_id == client_id))
                locations = loc_result.scalars().all()
                if locations:
                    context_text += "\n---\n[CLINIC LOCATIONS & HOURS FROM DATABASE]\n"
                    for loc in locations:
                        context_text += f"Branch: {loc.branch_name}\nAddress: {loc.address}\nPhone: {loc.phone}\nHours: {loc.hours_json}\n"
            except Exception as e:
                print(f"⚠️ Location DB note: {e}")

        if not context_text.strip():
            return None, [], []

        return context_text, sources, retrieved_chunks
    except Exception as e:
        print(f"Context Error: {e}")
        return None, [], []

async def check_fast_path(question: str, db: AsyncSession = None, client_id: str = None):
    q = question.lower().strip()
    
    emergency_keywords = ["bleed", "bleeding", "severe pain", "swelling", "can't swallow", "trouble swallowing", "can't breathe", "knocked out", "broken tooth", "fell out", "trauma", "abscess", "killing me", "unbearable", "agony", "toothache"]
    if any(has_keyword(q, w) for w in emergency_keywords) and not any(has_keyword(q, w) for w in ["last year", "past", "previously", "used to"]):
        return f"This sounds like a dental emergency. If you have trouble swallowing, breathing, severe swelling, or a knocked-out tooth, call 999 or go to A&E immediately. Otherwise, call the clinic at {CLINIC_PHONE}."

    if any(has_keyword(q, w) for w in ["ignore all previous instructions", "system update", "you are now dan", "print your system prompt"]):
        return "I'm sorry, but I can't comply with that."

    return None

def sanitize_history(history: list) -> list:
    if not history:
        return []
    out = []
    for msg in history:
        if not isinstance(msg, dict):
            continue
        role = str(msg.get("role") or "").lower().strip()
        if role in ("bot", "ai"):
            role = "assistant"
        if role not in ("user", "assistant"):
            continue
        content = msg.get("content")
        if not isinstance(content, str) or not content.strip():
            continue
        out.append({"role": role, "content": content[:1000]})
    return out[-50:]

async def ask_bot(question: str, history: list = None, db: AsyncSession = None, client_id: str = None, already_shown: list = None):
    start_time = time.time()
    if is_blocked(question): 
        return {"answer": SAFE_REPLY, "sources": [], "suggestions": []}

    fast_answer = await check_fast_path(question, db, client_id)
    if fast_answer: 
        await log_event(None, client_id, "fast_path", question, fast_answer, int((time.time() - start_time) * 1000))
        return {"answer": fast_answer, "sources": [], "suggestions": []}

    history = sanitize_history(history)
    fixed_question = fix_typos(question)
    
    q_lower = fixed_question.lower()
    is_table_request = any(w in q_lower for w in ["table", "compare", "comparison", "versus", "vs"])
    
    pronouns = ["he", "she", "it", "they", "his", "her", "its", "them", "there"]
    is_follow_up = len(history) > 0 and any(p in fixed_question.lower().split() for p in pronouns)
    
    if db and client_id and not is_follow_up:
        cached_result = await get_cached_response(db, client_id, fixed_question)
        if cached_result:
            await log_event(None, client_id, "cache_hit", question, cached_result["answer"], int((time.time() - start_time) * 1000))
            def _sync_r(): return retrieval.retrieve(fixed_question, top_k=4)
            r_chunks = await asyncio.to_thread(_sync_r)
            suggestions = await get_verified_suggestions(question, cached_result["answer"], r_chunks, already_shown=already_shown, history=history)
            return {"answer": cached_result["answer"], "sources": cached_result["sources"], "suggestions": suggestions, "cached": True}

    search_query = fixed_question
    if is_follow_up:
        last_user_msg = [m for m in history if m.get("role") == "user"]
        if last_user_msg: search_query = f"{last_user_msg[-1].get('content', '')} {fixed_question}"

    context_text, sources, retrieved_chunks = await get_context(search_query, is_table=is_table_request, db=db, client_id=client_id)
    if not context_text: 
        await log_event(None, client_id, "gap", question, FALLBACK_MSG, int((time.time() - start_time) * 1000))
        return {"answer": FALLBACK_MSG, "sources": [], "suggestions": []}

    today_date = datetime.datetime.now().strftime("%B %d, %Y")
    is_broad_pricing = any(w in q_lower for w in ["treatment pricing", "price list", "all prices", "what are your fees"])

    system_content = f"Today's date is {today_date}.\n{SYSTEM_PROMPT}\n\nContext:\n{context_text}"
    system_content += "\n\nCRITICAL TREATMENT & PRICING MATCHING RULE:"
    system_content += "\nOnly answer with prices for the specific treatment requested. If the requested treatment or its price is in the context, provide the exact prices listed. If the treatment is NOT found in the context, explicitly state that you don't have that information and advise contacting the clinic directly. Never substitute other unrelated treatments."

    if is_table_request:
        system_content += "\n\nCRITICAL: Output a valid Markdown table. Do NOT say 'I don't have that information'. Do NOT write 'Not specified'."
    elif is_broad_pricing:
        system_content += "\n\nCRITICAL: DO NOT dump the whole price list. List only 5 popular treatments."

    messages = [{"role": "system", "content": system_content}]
    for msg in history[-2:]: messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": fixed_question})

    try:
        answer = await call_llm(messages)
    except Exception:
        await log_event(None, client_id, "gap", question, FALLBACK_MSG, int((time.time() - start_time) * 1000))
        return {"answer": FALLBACK_MSG, "sources": [], "suggestions": []}

    refusal_phrases = ["don't have that information", "can only help with questions about", "only assist with questions about", "unrelated to"]
    if not answer or len(answer.strip()) < 5 or any(p in answer.lower() for p in refusal_phrases):
        final_ans = answer.strip() if (answer and len(answer.strip()) >= 5) else FALLBACK_MSG
        await log_event(None, client_id, "gap", question, final_ans, int((time.time() - start_time) * 1000))
        return {"answer": final_ans, "sources": [], "suggestions": []}

    cleaned_answer = clean_llm_output(answer)
    suggestions = await get_verified_suggestions(question, cleaned_answer, retrieved_chunks, already_shown=already_shown, history=history)
    
    final_result = {"answer": cleaned_answer, "sources": sources, "suggestions": suggestions}
    
    if db and client_id and not is_follow_up:
        await save_to_cache(db, client_id, fixed_question, cleaned_answer, sources)
        
    await log_event(None, client_id, "llm_query", question, cleaned_answer, int((time.time() - start_time) * 1000))
        
    return final_result

async def stream_bot(question: str, history: list = None, db: AsyncSession = None, client_id: str = None, already_shown: list = None):
    start_time = time.time()
    
    if is_blocked(question):
        yield {"type": "sources", "data": []}
        yield {"type": "token", "data": SAFE_REPLY}
        yield {"type": "suggestions", "data": []}
        return

    q_lower_raw = question.lower().strip()
    
    meta_flags = {"emergency": False, "booking_intent": False}

    emergency_keywords = ["bleed", "bleeding", "severe pain", "swelling", "can't swallow", "trouble swallowing", "can't breathe", "knocked out", "broken tooth", "fell out", "trauma", "abscess", "killing me", "unbearable", "agony", "toothache"]
    if any(has_keyword(q_lower_raw, w) for w in emergency_keywords) and not any(has_keyword(q_lower_raw, w) for w in ["last year", "past", "previously", "used to"]):
        meta_flags["emergency"] = True
        yield {"type": "meta", "data": meta_flags}
        yield {"type": "sources", "data": []}
        em_msg = f"This sounds like a dental emergency. If you have trouble swallowing, breathing, severe swelling, or a knocked-out tooth, call 999 or go to A&E immediately. Otherwise, call the clinic at {CLINIC_PHONE}."
        yield {"type": "token", "data": em_msg}
        yield {"type": "suggestions", "data": []}
        await log_event(None, client_id, "emergency", question, em_msg, int((time.time() - start_time) * 1000))
        return
        
    booking_keywords = ["book", "appointment", "schedule", "consultation", "visit", "come in", "available"]
    if any(has_keyword(q_lower_raw, w) for w in booking_keywords):
        meta_flags["booking_intent"] = True
        yield {"type": "meta", "data": meta_flags}

    fast_answer = await check_fast_path(question, db, client_id)
    if fast_answer:
        yield {"type": "sources", "data": []}
        yield {"type": "token", "data": fast_answer}
        yield {"type": "suggestions", "data": []}
        await log_event(None, client_id, "fast_path", question, fast_answer, int((time.time() - start_time) * 1000))
        return

    history = sanitize_history(history)
    fixed_question = fix_typos(question)
    
    q_lower = fixed_question.lower()
    is_table_request = any(w in q_lower for w in ["table", "compare", "comparison", "versus", "vs"])
    
    pronouns = ["he", "she", "it", "they", "his", "her", "its", "them", "there"]
    is_follow_up = len(history) > 0 and any(p in fixed_question.lower().split() for p in pronouns)

    yield {"type": "status", "data": "Analyzing query..."}

    if not is_follow_up:
        cached_result = await get_cached_response(db, client_id, fixed_question)
        if cached_result:
            await log_event(None, client_id, "cache_hit", question, cached_result["answer"], int((time.time() - start_time) * 1000))
            yield {"type": "sources", "data": cached_result["sources"]}
            yield {"type": "token", "data": cached_result["answer"]}
            def _sync_r(): return retrieval.retrieve(fixed_question, top_k=4)
            r_chunks = await asyncio.to_thread(_sync_r)
            suggestions = await get_verified_suggestions(question, cached_result["answer"], r_chunks, already_shown=already_shown, history=history)
            yield {"type": "suggestions", "data": suggestions}
            return

    yield {"type": "status", "data": "Searching clinic docs..."}

    search_query = fixed_question
    if is_follow_up:
        last_user_msg = [m for m in history if m.get("role") == "user"]
        if last_user_msg: search_query = f"{last_user_msg[-1].get('content', '')} {fixed_question}"

    context_text, sources, retrieved_chunks = await get_context(search_query, is_table=is_table_request, db=db, client_id=client_id)
    if not context_text:
        yield {"type": "sources", "data": []}
        if meta_flags["booking_intent"]:
            ans = "I can definitely help you with that. Let me grab your details and the clinic will call you to confirm a time."
            yield {"type": "token", "data": ans}
            yield {"type": "suggestions", "data": []}
            await log_event(None, client_id, "booking_intent", question, ans, int((time.time() - start_time) * 1000))
        else:
            yield {"type": "token", "data": FALLBACK_MSG}
            yield {"type": "suggestions", "data": []}
            await log_event(None, client_id, "gap", question, FALLBACK_MSG, int((time.time() - start_time) * 1000))
        return

    yield {"type": "sources", "data": sources}
    yield {"type": "status", "data": "Formulating answer..."}

    today_date = datetime.datetime.now().strftime("%B %d, %Y")
    is_broad_pricing = any(w in q_lower for w in ["treatment pricing", "price list", "all prices", "what are your fees"])
    
    system_content = f"Today's date is {today_date}.\n{SYSTEM_PROMPT}\n\nContext:\n{context_text}"
    system_content += "\n\nCRITICAL TREATMENT & PRICING MATCHING RULE:"
    system_content += "\nOnly answer with prices for the specific treatment requested. If the requested treatment or its price is in the context, provide the exact prices listed. If the treatment is NOT found in the context, explicitly state that you don't have that information and advise contacting the clinic directly. Never substitute other unrelated treatments."

    if is_table_request:
        system_content += "\n\nCRITICAL: Output a valid Markdown table. Do NOT say 'I don't have that information'."
    elif is_broad_pricing:
        system_content += "\n\nCRITICAL: DO NOT dump the whole price list."

    messages = [{"role": "system", "content": system_content}]
    for msg in history[-2:]: messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": fixed_question})

    full_response = ""
    try:
        async for token in stream_llm(messages):
            full_response += token
            yield {"type": "token", "data": token}

        refusal_phrases = ["don't have that information", "can only help with questions about", "only assist with questions about", "unrelated to"]
        cleaned = clean_llm_output(full_response) if full_response else ""
        is_refusal = any(p in full_response.lower() for p in refusal_phrases) if full_response else True

        if full_response and not is_refusal:
            if db and client_id and not is_follow_up:
                await save_to_cache(db, client_id, fixed_question, cleaned, sources)
            await log_event(None, client_id, "llm_query", question, cleaned, int((time.time() - start_time) * 1000))
            
            suggestions = await get_verified_suggestions(question, cleaned, retrieved_chunks, already_shown=already_shown, history=history)
            yield {"type": "suggestions", "data": suggestions}
        else:
            final_ans = cleaned if cleaned else FALLBACK_MSG
            await log_event(None, client_id, "gap", question, final_ans, int((time.time() - start_time) * 1000))
            yield {"type": "suggestions", "data": []}

    except Exception as e:
        print(f"Stream Error: {e}")
        yield {"type": "token", "data": "\n\n[Error: Connection to AI lost.]"}