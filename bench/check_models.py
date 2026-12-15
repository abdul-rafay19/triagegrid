"""Check that models can do the real triage task. Pass model ids, or --list."""
import asyncio
import sys
import time

import httpx

from triagegrid import settings
from triagegrid.llm import LLMClient
from triagegrid.pipeline import Pipeline


async def main():
    for model in sys.argv[1:] or settings.MODELS:
        pipeline = Pipeline(LLMClient(models=[model], timeouts=[settings.TIMEOUTS[0]]))
        start = time.perf_counter()
        try:
            result = await pipeline.run("I have chest pain spreading to my left arm.")
            print(f"{model} -> OK, {result['level']}, {time.perf_counter() - start:.1f} s")
        except Exception as exc:
            print(f"{model} -> FAILED: {exc}")


if "--list" in sys.argv:
    reply = httpx.get(f"{settings.LLM_BASE_URL}/models", timeout=30,
                      headers={"Authorization": f"Bearer {settings.LLM_API_KEY}"})
    for item in reply.json()["data"]:
        print(item["id"])
else:
    asyncio.run(main())
