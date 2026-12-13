"""All configuration comes from environment variables."""
import os


def _env(name: str, default: str) -> str:
    return os.getenv(name) or default


REDIS_URL = _env("REDIS_URL", "redis://localhost:6379/0")
LLM_BASE_URL = _env("LLM_BASE_URL", "http://localhost:9000/v1")
LLM_API_KEY = _env("LLM_API_KEY", "mock-key")
MODELS = [_env("LLM_PRIMARY_MODEL", "mock-primary"),
          _env("LLM_SECONDARY_MODEL", "mock-secondary"),
          _env("LLM_FALLBACK_MODEL", "mock-fallback")]
TIMEOUTS = [float(x) for x in _env("MODEL_TIMEOUTS", "15,25,15").split(",")]
# Must exceed the sum of the model timeouts, or slow jobs would run twice.
VISIBILITY_TIMEOUT = int(_env("VISIBILITY_TIMEOUT", "90"))
RESULT_TTL = 3600
