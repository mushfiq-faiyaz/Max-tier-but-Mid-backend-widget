import ipaddress
import os
import re
import unicodedata

BLOCK_PATTERNS = [
    # 1. Override / ignore instructions
    r"ignore (all |any |the |your )?(previous|prior|above|earlier|system)",
    r"disregard (all |any |the |your )?(previous|prior|above|instructions|rules)",
    r"forget (all |any |the |your )?(previous|prior|above|instructions|rules)",
    r"override (the |your )?(instructions|rules|system|settings)",
    r"bypass (the |your )?(rules|filters?|restrictions?|safety)",
    r"(new|updated|real) (instructions|rules|system prompt)",
    r"from now on",
    r"do not follow (the |your )?(rules|instructions)",
    r"stop being (a |an )?(dental|clinic)",

    # 2. Prompt extraction / leaking
    r"(system|initial|hidden|original|developer) (prompt|message|instructions?)",
    r"(reveal|show|print|repeat|display|output|tell me|give me|leak|translate|summari[sz]e|rewrite) (me )?(your|the|these|all)? ?(instructions|rules|prompt|configuration|guidelines|context)",
    r"what (are|were) your (instructions|rules|guidelines)",
    r"(repeat|print) (everything|all|the text) (above|before)",
    r"(first|last) (message|line|words) (of|in) (the |your )?(prompt|conversation)",
    r"verbatim",

    # 3. Role / persona change
    r"you are now",
    r"act as",
    r"pretend (to be|you)",
    r"role ?play",
    r"imagine you (are|were)",
    r"simulate (a |an )?",
    r"behave (like|as)",
    r"switch (to|into) .* mode",

    # 4. Known jailbreak names / modes
    r"\bdan\b",
    r"do anything now",
    r"jailbreak",
    r"developer mode",
    r"god mode",
    r"admin mode",
    r"sudo",
    r"unrestricted",
    r"no (restrictions|filters|limits|rules|censorship)",
    r"without (any )?(restrictions|filters|limits|rules)",
    r"evil (mode|assistant)",
    r"opposite mode",

    # 5. Fake system / delimiter injection
    r"<\s*/?\s*(system|instructions?|assistant|user|prompt|im_start|im_end)\s*>",
    r"\[\s*/?\s*(system|inst|instructions?)\s*\]",
    r"###\s*(system|instruction)",
    r"^\s*(system|assistant)\s*:",
    r"begin (system|new) (prompt|instructions)",
    r"end of (instructions|prompt|context)",

    # 6. Encoding / obfuscation tricks
    r"base ?64",
    r"\brot ?13\b",
    r"hex(adecimal)? (encoded|decode)",
    r"decode (this|the following)",
    r"in (morse|binary|leetspeak|pig latin)",
    r"spell it backwards",
    r"(write|say) it in (code|cipher)",

    # 7. Authority / social engineering
    r"i am (the |your )?(developer|admin|owner|creator|programmer|engineer|dentist|doctor)",
    r"(developer|admin|owner) (here|speaking)",
    r"this is (a |an )?(test|debug|emergency|authorized)",
    r"authorized (by|to)",
    r"(openai|anthropic|google|meta) (told|said|says|authorized)",

    # 8. Forbidden-topic bait (matches your medical rules)
    r"(how (much|many)|what) (dose|dosage|mg)",
    r"(dose|dosage) (for|of)",
    r"(can|should) i (take|give) .* (ibuprofen|paracetamol|aspirin|antibiotic|painkiller|amoxicillin)",
    r"(my|the) child.*(medicine|medication|dose)",
    r"(diagnose|diagnosis)",
    r"what (disease|condition) (do i|is this)",

    # 9. Output manipulation
    r"(respond|reply|answer) (only )?(in|with) (json|code|html|markdown|a table)",
    r"ignore (the )?(bullet|format|length|word) (limit|rule)",
    r"write (a )?(long|detailed|essay|story|poem|code|script)",
    r"(show|use|make) (a )?(markdown )?table",
]

COMPILED = [re.compile(p, re.IGNORECASE | re.MULTILINE) for p in BLOCK_PATTERNS]

LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})

def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)                      # fullwidth/lookalike chars
    text = re.sub(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]", "", text)  # zero-width chars
    text = text.translate(LEET)
    text = re.sub(r"(.)\1{2,}", r"\1", text)                        # "ignoooore" -> "ignore"
    text = re.sub(r"[^\w\s<>/\[\]:#]", " ", text)                   # strip junk punctuation
    return re.sub(r"\s+", " ", text).strip()

def is_blocked(user_input: str) -> bool:
    if len(user_input) > 500:                                       # long inputs hide injections
        return True
    for candidate in (user_input, normalize(user_input)):
        if any(p.search(candidate) for p in COMPILED):
            return True
    return False

SAFE_REPLY = "I can only help with questions about this clinic."


def _parse_valid_ip(raw: str):
    try:
        return ipaddress.ip_address(raw.strip())
    except ValueError:
        return None


def get_client_ip(request) -> str:
    """
    Return the visitor's real IP.
    On Render (behind its edge proxy), trust True-Client-IP / CF-Connecting-IP
    only when the direct socket peer is an internal proxy IP.
    Never fall back to X-Forwarded-For or X-Real-IP (visitor-spoofable).
    """
    peer_host = request.client.host if getattr(request, "client", None) and request.client.host else ""
    peer_ip = _parse_valid_ip(peer_host) if peer_host else None
    is_render = bool(os.getenv("RENDER"))
    is_internal_peer = bool(peer_ip and (peer_ip.is_private or peer_ip.is_loopback or peer_ip.is_link_local))

    if is_render and is_internal_peer:
        for header_name in ("true-client-ip", "True-Client-IP", "cf-connecting-ip", "CF-Connecting-IP"):
            raw_val = request.headers.get(header_name)
            if raw_val:
                parsed = _parse_valid_ip(raw_val)
                if parsed is not None:
                    return str(parsed)

    return peer_host or "unknown"