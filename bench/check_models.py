"""Check that each configured model really answers. Uses the settings in .env.

  python -m bench.check_models          test the three configured models
  python -m bench.check_models --list   list the model ids your key can see
"""
import sys

import httpx

from triagegrid import settings

base = settings.LLM_BASE_URL
headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}"}

if "--list" in sys.argv:
    for model in httpx.get(f"{base}/models", headers=headers, timeout=30).json()["data"]:
        print(model["id"])
    sys.exit()

for model in settings.MODELS:
    try:
        r = httpx.post(f"{base}/chat/completions", headers=headers, timeout=30,
                       json={"model": model, "max_tokens": 5,
                             "messages": [{"role": "user", "content": "Say OK"}]})
        print(f"{model} -> {'OK' if r.status_code == 200 else f'HTTP {r.status_code}'}")
    except httpx.HTTPError as exc:
        print(f"{model} -> {type(exc).__name__}")
