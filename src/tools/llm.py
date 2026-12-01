"""Provider-agnostic chat call returning (text, usage), with usage normalized across providers.

Author: Brent Thompson <brent.thompson@ucf.edu>
"""
import time
import hashlib
import json
import math
import re
import sqlite3
from dataclasses import dataclass

from src.config import CACHE, EMBED, EMBED_DB, GEMINI_LIMITS, LLM, MAX_OUTPUT_TOKENS, MAX_RETRIES, TEMPERATURE, secret
from src.tools import gemini_quota, workers
from src.tools.progress import log


@dataclass
class Usage:
    input_tokens: int = 0   # all prompt tokens, cached included
    cached_tokens: int = 0  # prompt tokens served from the provider cache
    output_tokens: int = 0
    latency_s: float = 0.0
    cache_hit: bool = False


_clients = {}
_quota = None


def _get_client(profile=None):
    profile = LLM if profile is None else profile
    identity = (profile["provider"], profile["base_url"], profile["api_key_env"])
    if identity not in _clients:
        key = secret(profile["api_key_env"])
        if profile["provider"] == "anthropic":
            import anthropic
            _clients[identity] = anthropic.Anthropic(api_key=key, base_url=profile["base_url"], max_retries=MAX_RETRIES)
        else:
            import openai
            gemini = profile.get("api_key_env") == "GEMINI_API_KEY"
            _clients[identity] = openai.OpenAI(api_key=key or "none", base_url=profile["base_url"],
                                              max_retries=0 if gemini or profile.get("outage_wait_s") else MAX_RETRIES,
                                              timeout=profile.get("timeout", 600))
    return _clients[identity]


def _server_alive(profile: dict) -> bool:
    """Whether the model server answers at all. A 500 from a server that is up concerns that one request (vLLM
    rejects it when, e.g., gpt-oss emits a tool-call token that the JSON grammar cannot accept), not an outage."""
    import urllib.request
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        opener.open(profile["base_url"].rstrip("/") + "/models", timeout=5).close()
        return True
    except Exception:
        return False


def _outage_safe(profile: dict, request):
    """A local server (Ollama) that is restarting, reloading the model or briefly gone: after the client's own
    retries, wait and try again for up to profile['outage_wait_s'] (default 0: fail at once) before giving up."""
    import openai
    if profile.get("outage_wait_s", 0):
        for attempt in range(3):
            try:
                with workers.slot() as generation:
                    return request()
            except (openai.APIConnectionError, openai.APITimeoutError, openai.APIStatusError) as e:
                status = getattr(e, "status_code", None)
                if status == 500 and _server_alive(profile):
                    raise  # the server is up: this request failed, waiting will not help
                timeout = isinstance(e, openai.APITimeoutError)
                memory = any(s in str(e).lower() for s in ("out of memory", "overloaded", "insufficient memory"))
                transient = isinstance(e, (openai.APIConnectionError, openai.APITimeoutError)) or status in (429, 500, 502, 503, 504) or memory
                if not transient:
                    raise
                if timeout or memory or status in (429, 503):
                    workers.fallback(type(e).__name__ if not status else f"HTTP {status}", timeout=timeout,
                                     generation=generation)
                if attempt == 2:
                    break  # still down: wait out the outage below
                delay = 5 * 2 ** attempt
                log(f"local model request failed ({type(e).__name__}); retry {attempt + 1}/2 in {delay}s")
                time.sleep(delay)
    budget, waited = profile.get("outage_wait_s", 0), 0
    while True:
        try:
            if budget:  # waiting out an outage still respects the run-wide request limit
                with workers.slot():
                    return request()
            return request()
        except (openai.APIConnectionError, openai.APITimeoutError, openai.InternalServerError) as e:
            if waited >= budget or isinstance(e, openai.InternalServerError) and _server_alive(profile):
                raise
            log(f"  model server unavailable ({type(e).__name__}); retrying in 60 s "
                f"({waited // 60} of {budget // 60} min waited)")
            time.sleep(60)
            waited += 60


MIN_OUTPUT_TOKENS = 1024  # below this a JSON answer would be cut off; the rows are re-sent in smaller batches instead


def _context_room(message: str) -> int | None:
    """Output tokens the server's context window leaves for this prompt, read from its context-length error (vLLM:
    "maximum context length is 24576 tokens ... your prompt contains 16757 input tokens"); None for other errors."""
    limit = re.search(r"maximum context length is (\d+)", message)
    prompt = re.search(r"prompt contains (\d+) input tokens|\((\d+) in the messages", message)
    if not limit or not prompt:
        return None
    return int(limit.group(1)) - int(prompt.group(1) or prompt.group(2)) - 16


def chat(system: str, user: str, model: str, max_tokens: int = MAX_OUTPUT_TOKENS,
         profile: dict | None = None) -> tuple[str, Usage]:
    """One JSON-returning call. The system prompt is the stable, cacheable prefix. A request the server itself
    fails (HTTP 500 while the server is up) returns "", so callers treat it like a reply that is not JSON: rows are
    re-sent in smaller batches and then fall back to recorded defaults, and the run goes on. A prompt that leaves too
    little of the server's context window for max_tokens is retried once with the room that is left, or returns ""."""
    import openai
    profile = LLM if profile is None else profile
    client = _get_client(profile)
    gemini = profile.get("api_key_env") == "GEMINI_API_KEY"
    kw = {"temperature": TEMPERATURE} if TEMPERATURE is not None else {}
    t0 = time.perf_counter()
    if profile["provider"] == "anthropic":
        r = client.messages.create(
            model=model, max_tokens=max_tokens,
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}], **kw)
        text = "".join(b.text for b in r.content if b.type == "text")
        u = r.usage
        cached = u.cache_read_input_tokens or 0
        usage = Usage(u.input_tokens + cached + (u.cache_creation_input_tokens or 0), cached, u.output_tokens)
    else:
        if gemini:
            global _quota
            if _quota is None:
                _quota = gemini_quota.GeminiQuota(CACHE / "gemini_quota.sqlite3", GEMINI_LIMITS)
            r = gemini_quota.call(client, model, system, user,
                                  {**kw, **profile.get("request", {}), "max_tokens": max_tokens}, _quota, MAX_RETRIES)
        else:
            request = {**kw, **profile.get("request", {})}  # a profile may set its own temperature
            create = lambda req: _outage_safe(profile, lambda: client.chat.completions.create(
                model=model, response_format={"type": "json_object"},
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}], **req))
            try:
                try:
                    r = create(request)
                except openai.BadRequestError as e:
                    room = _context_room(str(e))
                    if room is None:
                        raise
                    if room < MIN_OUTPUT_TOKENS:
                        log(f"  prompt fills the context window ({room} output tokens left); counted as a reply without JSON")
                        return "", Usage(latency_s=round(time.perf_counter() - t0, 3))
                    log(f"  prompt leaves {room} output tokens of the context window; retrying with that limit")
                    r = create({**request, "max_tokens": room})
            except openai.InternalServerError as e:
                if not _server_alive(profile):
                    raise
                log(f"  server failed this request ({str(e)[:100]}); counted as a reply without JSON")
                return "", Usage(latency_s=round(time.perf_counter() - t0, 3))
        text = r.choices[0].message.content or ""
        u = r.usage
        details = getattr(u, "prompt_tokens_details", None)
        usage = Usage(u.prompt_tokens, getattr(details, "cached_tokens", 0) or 0, u.completion_tokens)
    usage.latency_s = round(time.perf_counter() - t0, 3)
    return text, usage


def embed(texts: list[str], batch: int = 100) -> tuple[list[list[float]], Usage]:
    """Embeddings from an OpenAI-compatible /embeddings endpoint (OpenAI, Ollama, vLLM, Gemini).
    Paced to EMBED['inputs_per_minute']; on a quota error it waits the delay the provider asks for."""
    if batch < 1:
        raise ValueError("Embedding batch size must be positive")
    if not isinstance(texts, list) or any(not isinstance(t, str) for t in texts):
        raise ValueError("Embedding inputs must be a list of strings")
    if not texts:
        return [], Usage()
    if not EMBED["model"]:
        raise ValueError("Set EMBED['model'] before requesting embeddings")
    EMBED_DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(EMBED_DB, timeout=60)
    try:
        con.execute("CREATE TABLE IF NOT EXISTS embeddings (key TEXT PRIMARY KEY, vector TEXT NOT NULL)")
        identity = json.dumps([EMBED["base_url"], EMBED["model"], EMBED.get("cache_version", 1)])
        keys = {t: hashlib.sha256((identity + "\n" + t).encode()).hexdigest() for t in dict.fromkeys(texts)}
        found = {}
        for t, digest in keys.items():
            saved = con.execute("SELECT vector FROM embeddings WHERE key=?", (digest,)).fetchone()
            if saved:
                try:
                    v = json.loads(saved[0])
                    if isinstance(v, list) and v and all(isinstance(x, (int, float)) and math.isfinite(x) for x in v) \
                            and any(v):
                        found[t] = v
                except (ValueError, TypeError):
                    pass
        todo = [t for t in keys if t not in found]
        if len({len(v) for v in found.values()}) > 1:
            raise ValueError("Cached embedding dimensions disagree; bump EMBED['cache_version']")
        if not todo:
            return [found[t] for t in texts], Usage(cache_hit=True)
        vectors, usage = _embed_uncached(todo, batch)
        if len(vectors) != len(todo) or not vectors or any(
                not v or len(v) != len(vectors[0]) or not all(math.isfinite(x) for x in v) or not any(v)
                for v in vectors):
            raise ValueError("Embedding provider returned missing, inconsistent, or invalid vectors")
        if any(len(v) != len(vectors[0]) for v in found.values()):
            raise ValueError("Cached embedding dimension changed; bump EMBED['cache_version']")
        con.executemany("INSERT OR REPLACE INTO embeddings VALUES (?,?)",
                        [(keys[t], json.dumps(v)) for t, v in zip(todo, vectors)])
        con.commit()
        found.update(zip(todo, vectors))
        return [found[t] for t in texts], usage
    finally:
        con.close()


def _embed_uncached(texts: list[str], batch: int) -> tuple[list[list[float]], Usage]:
    """Provider request for only the texts missing from the persistent embedding cache."""
    import re
    import openai
    client = openai.OpenAI(api_key=secret(EMBED["api_key_env"]) or "none", base_url=EMBED["base_url"],
                           max_retries=0 if "localhost:11434" in EMBED["base_url"] else MAX_RETRIES, timeout=120)
    per_minute = EMBED.get("inputs_per_minute")
    batch = min(batch, per_minute) if per_minute else batch
    t0, vectors, tokens = time.perf_counter(), [], 0
    for i in range(0, len(texts), batch):
        if per_minute and i:
            log(f"  embedding quota: pausing 60s before labels {i + 1}-{min(i + batch, len(texts))} of {len(texts)}")
            time.sleep(60)
        for attempt in range(5):
            try:
                r = _outage_safe({"outage_wait_s": 900} if "localhost:11434" in EMBED["base_url"] else {},
                                 lambda: client.embeddings.create(model=EMBED["model"], input=texts[i:i + batch]))
                break
            except openai.RateLimitError as e:
                if "localhost:11434" in EMBED["base_url"]:
                    raise  # local retry budget was already exhausted by _outage_safe
                wait = float(m.group(1)) + 2 if (m := re.search(r"retry in ([\d.]+)s", str(e))) else 30 * (attempt + 1)
                if attempt == 4:
                    raise
                log(f"  embedding quota hit; waiting {wait:.0f}s")
                time.sleep(wait)
        vectors += [d.embedding for d in sorted(r.data, key=lambda d: d.index)]
        tokens += getattr(r.usage, "prompt_tokens", 0) or 0
    return vectors, Usage(tokens, 0, 0, round(time.perf_counter() - t0, 3))
