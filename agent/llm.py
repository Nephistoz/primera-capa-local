"""Modelo local servido por OVMS en esta computadora. La dirección está bloqueada a 127.0.0.1: no hay respaldo silencioso en la nube."""
import os
from urllib.parse import urlparse

from langchain_openai import ChatOpenAI

from agent.policy import HOSTS_MODELO

URL = "http://127.0.0.1:8000/v3"
MODELO = "OpenVINO/Qwen3-1.7B-int4-ov"


def nombre_modelo() -> str:
    return os.environ.get("LLM_MODEL") or MODELO


def get_llm() -> ChatOpenAI:
    url = os.environ.get("LLM_BASE_URL") or URL
    if urlparse(url).hostname not in HOSTS_MODELO:
        raise SystemExit(f"Bloqueado: el modelo debe correr en esta computadora ({', '.join(HOSTS_MODELO)}), no en {urlparse(url).hostname}.")
    return ChatOpenAI(model=nombre_modelo(), base_url=url, api_key="local", temperature=0, max_tokens=600, max_retries=0,
                      timeout=float(os.environ.get("LLM_TIMEOUT") or 120),
                      extra_body={"chat_template_kwargs": {"enable_thinking": False}})  # sin "pensar en voz alta": responde antes y en JSON
