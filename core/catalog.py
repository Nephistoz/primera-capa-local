"""Busca trabajos parecidos por palabras. Los datos de catalog.csv son sintéticos."""
import csv
import re
import unicodedata
from functools import cache

from core.caps import CORE_DATA
from core.pricing import quote

MIN_SCORE = 0.2
_COMUNES = set("de del la el los las un una para por con mi se me que en y o a al es su lo no".split())


def _tokens(text: str) -> set[str]:
    plain = unicodedata.normalize("NFD", (text or "").lower())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return set(re.findall(r"[a-z0-9]+", plain)) - _COMUNES


@cache
def load_catalog() -> tuple[dict, ...]:
    with open(CORE_DATA / "catalog.csv", encoding="utf-8", newline="") as f:
        rows = csv.DictReader(line for line in f if not line.startswith("#"))
        return tuple({"id": r["id"], "pieza": r["pieza"], "vehiculo": r["vehiculo"], "palabras_clave": r["palabras_clave"],
                      "est": {"material": r["material"], "impresora": r["impresora"], "gramos": float(r["gramos"]), "horas": float(r["horas"]),
                              "cad": float(r["cad_h"]), "post": float(r["post_h"]), "envio": 0}} for r in rows)


def search(text: str, k: int = 3) -> list[dict]:
    words, found = _tokens(text), []
    for r in load_catalog():
        pieza, auto = _tokens(r["pieza"]), _tokens(r["vehiculo"])
        hits = words & (pieza | _tokens(r["palabras_clave"]))
        if hits:  # coincidir solo en el auto no es la misma pieza
            score = min(1, (len(hits) + len(words & auto)) / len(pieza | auto))
            found.append({"id": r["id"], "pieza": r["pieza"], "vehiculo": r["vehiculo"], "score": round(score, 2), "est": r["est"]})
    return sorted(found, key=lambda m: -m["score"])[:k]


def confirmado(texto_cliente: str, trabajo_id: str, minimo: float) -> bool:
    """¿Las palabras del propio cliente también apuntan a ese trabajo? El modelo a veces cambia la pieza por una del catálogo."""
    return any(m["id"] == trabajo_id and m["score"] >= minimo for m in search(texto_cliente, len(load_catalog())))


def range_for(text: str, caps: dict) -> dict | None:
    """Solo para el Taller: el cliente no ve rangos (diseño §14)."""
    matches = search(text)
    if not matches or matches[0]["score"] < MIN_SCORE:
        return None
    est = matches[0]["est"]
    return {"min": quote({**est, "cad": 0}, 1, caps)["precio"], "max": quote(est, 1, caps)["precio"], "matches": matches}
