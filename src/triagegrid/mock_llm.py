"""A stand-in for the NVIDIA NIM API, for repeatable load and fault tests.

It is NOT a language model: it waits, then labels the text by keywords.
Its labels say nothing about triage accuracy.
"""
import asyncio
import hashlib
import json
import os
import re
import time
from collections import Counter, deque

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI()
config = {
    "latency_s": float(os.getenv("MOCK_LATENCY_S", "2.0")),
    "jitter_s": float(os.getenv("MOCK_JITTER_S", "0.5")),
    "rpm": int(os.getenv("MOCK_RPM", "0")),  # 0 = no rate limit
    "hang_models": [],
}
calls, recent = Counter(), deque()

EMERGENCY = ("chest pain", "can't breathe", "difficulty breathing", "unconscious", "slurred",
             "face drooping", "heavy bleeding", "stiff neck", "throat is swelling", "worst headache")
URGENT = ("fever", "vomiting", "infection", "persistent", "burning when", "dizzy", "abdominal pain")


@app.post("/v1/chat/completions")
async def chat(request: Request):
    body = await request.json()
    model, prompt = body["model"], body["messages"][-1]["content"]
    calls[model] += 1

    now = time.monotonic()
    while recent and now - recent[0] > 60:
        recent.popleft()
    if config["rpm"] and len(recent) >= config["rpm"]:
        return JSONResponse({"error": "rate limit"}, status_code=429)
    recent.append(now)

    if model in config["hang_models"]:
        await asyncio.sleep(120)

    match = re.search(r'PATIENT: "(.*?)"\nAGE', prompt, re.S)
    text = (match.group(1) if match else prompt).lower()
    # Same input gives the same delay, so runs are comparable.
    frac = int(hashlib.sha256(text.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    await asyncio.sleep(max(0.0, config["latency_s"] + (2 * frac - 1) * config["jitter_s"]))

    level = ("EMERGENCY" if any(k in text for k in EMERGENCY)
             else "URGENT" if any(k in text for k in URGENT) else "SELF_CARE")
    answer = {"chief_complaint": text[:80], "symptoms": [], "triage_level": level,
              "headline": "Mock result", "reasoning": "Keyword rule in the mock server.",
              "response": "Mock response.", "actions": ["Mock action"], "warning_signs": []}
    return {"choices": [{"message": {"content": json.dumps(answer)}}]}


@app.post("/admin/config")
async def set_config(request: Request):
    config.update(await request.json())
    return config


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/stats")
def stats():
    return {"calls_per_model": calls, "config": config,
            "primary": os.getenv("LLM_PRIMARY_MODEL") or "mock-primary"}
