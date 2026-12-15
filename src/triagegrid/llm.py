"""OpenAI-compatible client with a model fallback chain."""
import asyncio
import json
import logging

import httpx

from . import settings

log = logging.getLogger(__name__)
LEVELS = ("EMERGENCY", "URGENT", "SELF_CARE")


class LLMUnavailable(RuntimeError):
    pass


def parse_answer(text: str) -> dict:
    """Return the JSON object in a model reply, or raise ValueError."""
    text = text.split("</think>")[-1]
    start, end = text.find("{"), text.rfind("}") + 1
    if start < 0 or end <= start:
        raise ValueError("no JSON object in reply")
    data = json.loads(text[start:end])
    level = str(data.get("triage_level", "")).upper().replace("-", "_").replace(" ", "_")
    if level not in LEVELS:
        raise ValueError(f"unknown triage level: {level!r}")
    data["triage_level"] = level
    return data


class LLMClient:
    def __init__(self, models=None, timeouts=None, transport=None):
        self.models = models or settings.MODELS
        self.timeouts = timeouts or settings.TIMEOUTS
        self.http = httpx.AsyncClient(base_url=settings.LLM_BASE_URL, transport=transport,
                                      headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"})

    async def ask(self, prompt: str):
        """Try each model in turn. Returns (parsed_answer, model_name)."""
        errors = []
        for i, model in enumerate(self.models):
            limit = self.timeouts[min(i, len(self.timeouts) - 1)]
            payload = {"model": model, "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0.1, "max_tokens": 1500}
            try:
                # wait_for is a hard total limit; httpx timeouts apply per network read.
                reply = await asyncio.wait_for(
                    self.http.post("/chat/completions", json=payload, timeout=limit), limit)
                if reply.status_code == 401:
                    raise LLMUnavailable("the API key was rejected")
                reply.raise_for_status()
                text = reply.json()["choices"][0]["message"]["content"] or ""
                return parse_answer(text), model
            except LLMUnavailable:
                raise
            except (asyncio.TimeoutError, httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
                errors.append(f"{model}: {type(exc).__name__}")
                log.warning("model %s failed (%s), trying the next one", model, type(exc).__name__)
        raise LLMUnavailable("all models failed: " + "; ".join(errors))
