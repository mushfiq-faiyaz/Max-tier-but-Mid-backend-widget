import os
import time
from openai import OpenAI
from httpx import Timeout
from dotenv import load_dotenv

load_dotenv()

PROVIDERS = {
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "api_key_env": "OPENROUTER_API_KEY",
        "model_env": "OPENROUTER_MODEL",
        "default_model": (os.getenv("OPENROUTER_MODEL") or "").strip() or "openrouter/free",
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "api_key_env": "GROQ_API_KEY",
        "model_env": "GROQ_MODEL",
        "default_model": (os.getenv("GROQ_MODEL") or "").strip() or "openai/gpt-oss-20b",
    },
    "cohere": {
        "base_url": "https://api.cohere.ai/compatibility/v1",
        "api_key_env": "COHERE_API_KEY",
        "model_env": "COHERE_MODEL",
        "default_model": (os.getenv("COHERE_MODEL") or "").strip() or "command-a-03-2025",
    },
}

FALLBACK_CHAIN = [
    "openrouter",
    "groq",
    "cohere",
]

_FIRST_TOKEN_TIMEOUT_S = 3.0

# Cache clients so we don't build a new HTTP client (and re-open TLS)
# for every request / every fallback hop.
_sync_clients = {}
_stream_clients = {}


def _get_model(provider_name: str) -> str:
    config = PROVIDERS[provider_name]
    env_name = config.get("model_env")
    if env_name:
        val = (os.getenv(env_name) or "").strip()
        if val:
            return val
    return config["default_model"]


def _build_client(provider_name, read_timeout):
    config = PROVIDERS.get(provider_name)
    if not config:
        return None
    api_key = (os.getenv(config["api_key_env"]) or "").strip()
    if not api_key:
        return None
    return OpenAI(
        base_url=config["base_url"],
        api_key=api_key,
        timeout=Timeout(connect=2.0, read=read_timeout, write=2.0, pool=2.0),
    )


def _get_sync_client(name):
    if name not in _sync_clients:
        _sync_clients[name] = _build_client(name, read_timeout=12.0)
    return _sync_clients[name]


def _get_stream_client(name):
    if name not in _stream_clients:
        # Tight read timeout -> if a provider stalls for 3s between chunks,
        # we give up and immediately try the next provider.
        _stream_clients[name] = _build_client(name, read_timeout=3.0)
    return _stream_clients[name]


def _extract_stream_token(chunk):
    choices = getattr(chunk, "choices", None)
    if not choices:
        return None
    delta = getattr(choices[0], "delta", None)
    if delta is None:
        return None
    token = getattr(delta, "content", None)
    return token if token else None


def _trim_continuation_overlap(already_sent: str, new_text: str) -> str:
    if not already_sent or not new_text:
        return new_text
    max_overlap = min(len(already_sent), len(new_text), 60)
    for size in range(max_overlap, 0, -1):
        if already_sent.endswith(new_text[:size]):
            return new_text[size:]
    return new_text


def warm_up_clients():
    """Instantiate all provider clients at startup (no network I/O)."""
    for p in FALLBACK_CHAIN:
        _get_sync_client(p)
        _get_stream_client(p)
    print("✅ LLM clients pre-initialised")


def call_llm(messages: list, max_tokens: int = 600) -> str:
    last_error = None
    for provider_name in FALLBACK_CHAIN:
        client = _get_sync_client(provider_name)
        if client is None:
            continue
        model = _get_model(provider_name)
        try:
            print(f"🤖 Trying LLM: {provider_name} ({model})...")
            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.1,
                max_tokens=max_tokens,
            )
            content = response.choices[0].message.content
            if content is None or len(content.strip()) == 0:
                raise Exception("Received empty response (NoneType)")
            print(f"✅ Success with {provider_name}")
            return content.strip()
        except Exception as e:
            print(f"❌ {provider_name} failed: {e}")
            last_error = str(e)
            continue
    raise Exception(f"All AI models failed. Last error: {last_error}")


def stream_llm(messages: list, max_tokens: int = 600):
    last_error = None
    emitted_text = ""

    for provider_name in FALLBACK_CHAIN:
        client = _get_stream_client(provider_name)
        if client is None:
            continue
        model = _get_model(provider_name)
        is_continuation = bool(emitted_text)
        attempt_messages = (
            list(messages)
            + [
                {"role": "assistant", "content": emitted_text},
                {
                    "role": "user",
                    "content": "Continue seamlessly from the exact point where you stopped. Do not repeat any words you already wrote.",
                },
            ]
            if is_continuation
            else messages
        )

        response = None
        emitted_this_provider = False
        continuation_buf = ""
        flushed_continuation = not is_continuation
        attempt_start = time.monotonic()

        try:
            print(f"🌊 Streaming LLM: {provider_name} ({model})...")
            response = client.chat.completions.create(
                model=model,
                messages=attempt_messages,
                temperature=0.1,
                max_tokens=max_tokens,
                stream=True,
            )
            for chunk in response:
                if not emitted_this_provider and (time.monotonic() - attempt_start) > _FIRST_TOKEN_TIMEOUT_S:
                    raise TimeoutError(f"{provider_name} exceeded {_FIRST_TOKEN_TIMEOUT_S}s first-token timeout")

                token = _extract_stream_token(chunk)
                if not token:
                    continue

                if not flushed_continuation:
                    continuation_buf += token
                    if len(continuation_buf) < 40:
                        continue
                    trimmed = _trim_continuation_overlap(emitted_text, continuation_buf)
                    flushed_continuation = True
                    continuation_buf = ""
                    if trimmed:
                        emitted_this_provider = True
                        emitted_text += trimmed
                        yield trimmed
                    continue

                emitted_this_provider = True
                emitted_text += token
                yield token

            if not flushed_continuation and continuation_buf:
                trimmed = _trim_continuation_overlap(emitted_text, continuation_buf)
                if trimmed:
                    emitted_this_provider = True
                    emitted_text += trimmed
                    yield trimmed

            if not emitted_this_provider:
                raise ValueError(f"{provider_name} returned an empty stream")

            return
        except Exception as e:
            print(f"❌ Stream failed on {provider_name}: {e}")
            last_error = str(e)
            continue
        finally:
            if response is not None and hasattr(response, "close"):
                try:
                    response.close()
                except Exception:
                    pass

    raise Exception(f"All AI models failed to stream. Last error: {last_error}")