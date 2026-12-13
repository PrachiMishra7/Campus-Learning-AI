"""Groq LLM wrapper: retries, JSON parsing, connection validation."""
import json
import re
import time

import config


class LLMError(Exception):
    """Friendly error raised for any LLM problem (missing key, rate limit, bad output)."""


def is_configured() -> bool:
    return config.key_set(config.GROQ_API_KEY)


_client = None


def _get_client():
    global _client
    if not is_configured():
        raise LLMError("GROQ_API_KEY is missing. Add it to the .env file (see .env.example) and restart the app.")
    if _client is None:
        from groq import Groq
        _client = Groq(api_key=config.GROQ_API_KEY)
    return _client


def validate_connection():
    """Return (ok, message) - used by the sidebar status indicator."""
    if not is_configured():
        return False, "GROQ_API_KEY not set"
    try:
        _get_client().models.list()
        return True, f"Connected · {config.GROQ_MODEL}"
    except Exception as e:
        return False, f"Connection failed: {str(e)[:80]}"


def chat(prompt, system="You are a helpful academic assistant.", temperature=0.3,
         max_tokens=2048, json_mode=False, retries=3) -> str:
    client, last = _get_client(), None
    for attempt in range(retries):
        try:
            kw = dict(model=config.GROQ_MODEL, temperature=temperature, max_tokens=max_tokens,
                      messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}])
            if json_mode:
                kw["response_format"] = {"type": "json_object"}
            return client.chat.completions.create(**kw).choices[0].message.content or ""
        except Exception as e:
            last, msg = e, str(e).lower()
            if "invalid_api_key" in msg or "401" in msg:
                raise LLMError("Groq rejected the API key. Check GROQ_API_KEY in your .env file.")
            if "rate" in msg or "429" in msg:
                time.sleep(6 * (attempt + 1))
            elif json_mode and "json" in msg:
                json_mode = False
            else:
                time.sleep(1.5)
    raise LLMError(f"Groq request failed after {retries} attempts: {str(last)[:200]}")


def parse_json(text: str):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
        if m:
            return json.loads(m.group(1))
        raise


def chat_json(prompt, system="You are a helpful academic assistant.", temperature=0.3, max_tokens=4096):
    """Ask for a JSON object and parse it (one automatic repair retry)."""
    system += " Respond with ONE valid JSON object only - no commentary, no markdown."
    raw = chat(prompt, system, temperature, max_tokens, json_mode=True)
    try:
        return parse_json(raw)
    except Exception:
        raw = chat(prompt + "\n\nIMPORTANT: your previous reply was not valid JSON. Return valid JSON only.",
                   system, 0.1, max_tokens, json_mode=True)
        try:
            return parse_json(raw)
        except Exception:
            raise LLMError("The model returned malformed JSON twice. Please click Generate again.")
