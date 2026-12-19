"""Configuración del taller (core/data/capabilities.json), la misma que usa la página."""
import json
from pathlib import Path

CORE_DATA = Path(__file__).parent / "data"


def load_caps(path: Path = CORE_DATA / "capabilities.json") -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def with_pricing(caps: dict, overrides: dict | None) -> dict:
    return {**caps, "pricing": {**caps["pricing"], **(overrides or {})}}
