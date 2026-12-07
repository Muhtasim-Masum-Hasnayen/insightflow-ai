"""Optional OpenAI-compatible LLM interpretation.

Privacy: only the already-calculated answer is sent, never the dataset.
If the call fails or no key is set, the app returns the calculated answer alone.
"""
import json
import logging

import httpx

from app.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, LLM_PROVIDER

log = logging.getLogger(__name__)


def is_configured() -> bool:
    return LLM_PROVIDER != "none" and bool(LLM_API_KEY)


def interpret(question: str, facts: dict) -> str | None:
    if not is_configured():
        return None
    payload = {
        "model": LLM_MODEL,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": (
                "You are a business analyst. Use only the calculated facts provided. "
                "Do not compute new numbers. Explain in two or three sentences.")},
            {"role": "user", "content": f"Question: {question}\nCalculated facts: {json.dumps(facts)[:4000]}"},
        ],
    }
    try:
        resp = httpx.post(
            f"{LLM_BASE_URL.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {LLM_API_KEY}"},
            json=payload,
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as exc:  # network, auth, or schema errors must not break the answer
        log.warning("LLM interpretation unavailable: %s", exc)
        return None
