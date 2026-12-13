import asyncio
import json

import httpx
import pytest

from bench.common import load_cases, percentile
from triagegrid.llm import LLMClient, LLMUnavailable, parse_answer
from triagegrid.pipeline import Pipeline, clean_symptoms
from triagegrid.retrieval import Retriever


def reply(level):
    content = json.dumps({"triage_level": level})
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


def client(handler):
    return LLMClient(models=["a", "b"], timeouts=[1, 1], transport=httpx.MockTransport(handler))


def test_falls_back_when_first_model_fails():
    def handler(request):
        return httpx.Response(410) if json.loads(request.content)["model"] == "a" else reply("urgent")

    result = asyncio.run(Pipeline(client(handler)).run("fever for two days"))
    assert (result["level"], result["model_used"]) == ("URGENT", "b")


def test_raises_when_all_models_fail():
    with pytest.raises(LLMUnavailable):
        asyncio.run(client(lambda request: httpx.Response(429)).ask("x"))


def test_rejects_unknown_level():
    with pytest.raises(ValueError):
        parse_answer('{"triage_level": "MAYBE"}')


def test_retrieval_finds_relevant_entry():
    assert "Chest Pain" in Retriever().search("chest pain")[0]["title"]


def test_helpers():
    assert clean_symptoms("  fever\n\n and\tcough  ") == "fever and cough"
    assert percentile(list(range(1, 101)), 95) == 95
    assert len({c["symptoms"] for c in load_cases(200)}) == 100
