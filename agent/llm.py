"""El modelo se cambia con variables de entorno: Gemini gratuito aquí, uno local en el proyecto 5.4."""
import os

from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain_openai import ChatOpenAI


def get_llm() -> ChatOpenAI:
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("Falta GEMINI_API_KEY en el archivo .env")
    rpm = float(os.environ.get("LLM_RPM") or 10)
    return ChatOpenAI(model=os.environ.get("LLM_MODEL") or "gemini-flash-lite-latest", api_key=key, temperature=0, timeout=60, max_retries=4,
                      base_url=os.environ.get("LLM_BASE_URL") or "https://generativelanguage.googleapis.com/v1beta/openai/",
                      rate_limiter=InMemoryRateLimiter(requests_per_second=rpm / 60, max_bucket_size=2))
