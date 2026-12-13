"""Stateless API: accept a request, queue it, report its status."""
import os
import socket
import uuid
from typing import Optional

import redis
from celery.result import AsyncResult
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

from . import settings
from .tasks import celery, triage_task

app = FastAPI(title="TriageGrid")
store = redis.Redis.from_url(settings.REDIS_URL)
INSTANCE = os.getenv("HOSTNAME") or socket.gethostname()


class TriageIn(BaseModel):
    symptoms: str = Field(min_length=3, max_length=2000)
    age: Optional[int] = Field(None, ge=0, le=120)
    gender: Optional[str] = Field(None, max_length=30)


# Plain "def" endpoints: FastAPI runs them in a thread pool, so the blocking
# Redis calls do not stall the event loop.
@app.post("/triage", status_code=202)
def submit(body: TriageIn, response: Response):
    job_id = str(uuid.uuid4())
    store.setex(f"job:{job_id}", settings.RESULT_TTL, 1)
    triage_task.apply_async(kwargs=body.model_dump(), task_id=job_id)
    response.headers["X-Instance"] = INSTANCE
    return {"job_id": job_id}


@app.get("/triage/{job_id}")
def status(job_id: str, response: Response):
    if not store.exists(f"job:{job_id}"):
        raise HTTPException(404, "Unknown or expired job id")
    response.headers["X-Instance"] = INSTANCE
    job = AsyncResult(job_id, app=celery)
    state = job.state
    if state == "SUCCESS":
        return {"job_id": job_id, "status": "done", "result": job.result}
    if state == "FAILURE":
        return {"job_id": job_id, "status": "failed",
                "error": "The analysis service is temporarily unavailable."}
    return {"job_id": job_id, "status": "pending"}


@app.get("/workers")
def workers():
    replies = celery.control.ping(timeout=1.0)
    return {"count": len(replies), "workers": [name for r in replies for name in r]}


@app.get("/health")
def health():
    store.ping()
    return {"status": "ok", "instance": INSTANCE}
