"""The triage pipeline, shared by the baselines and the workers."""
import asyncio
import re
import time

from .llm import LLMClient
from .retrieval import Retriever

PROMPT = """You are a medical triage assistant. Analyze the patient input and return ONE JSON object.

PATIENT: "{symptoms}"
AGE: {age}
GENDER: {gender}

MEDICAL REFERENCES:
{references}

TRIAGE LEVELS:
- EMERGENCY: life-threatening, call emergency services now
- URGENT: see a doctor within 24-48 hours
- SELF_CARE: mild, manage at home

SAFETY RULE: if ANY red flag is present, answer EMERGENCY. Red flags: chest pain, difficulty
breathing, sudden severe headache, loss of consciousness, stroke symptoms, uncontrolled
bleeding, high fever with stiff neck, severe allergic reaction.

Return only JSON with these keys: "triage_level", "headline", "response",
"actions" (list), "warning_signs" (list)."""


def clean_symptoms(text: str) -> str:
    text = re.sub(r"[\x00-\x1f\x7f]", " ", text)
    return re.sub(r"\s+", " ", text).replace('"', "'").strip()[:2000]


class Pipeline:
    def __init__(self, llm: LLMClient = None):
        self.retriever = Retriever()
        self.llm = llm or LLMClient()

    async def run(self, symptoms: str, age=None, gender=None) -> dict:
        started = time.perf_counter()
        symptoms = clean_symptoms(symptoms)
        docs = self.retriever.search(symptoms)
        references = "\n".join(f"[{d['source']}] {d['content'][:300]}" for d in docs) or "None found."
        answer, model = await self.llm.ask(PROMPT.format(
            symptoms=symptoms, age=age if age is not None else "not given",
            gender=gender or "not given", references=references))
        return {"level": answer["triage_level"],
                "headline": answer.get("headline", ""),
                "response": answer.get("response", ""),
                "actions": answer.get("actions", []),
                "warning_signs": answer.get("warning_signs", []),
                "sources": sorted({d["source"] for d in docs}),
                "disclaimer": "Preliminary guidance only, not a diagnosis.",
                "model_used": model,
                "processing_s": round(time.perf_counter() - started, 3)}


class SyncPipeline:
    """Blocking wrapper for Celery. One event loop, so connections are reused."""

    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.pipeline = Pipeline()

    def run(self, **kwargs) -> dict:
        return self.loop.run_until_complete(self.pipeline.run(**kwargs))
