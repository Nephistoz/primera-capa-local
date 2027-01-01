"""Guardrails en código: lista blanca, límite de uso, destinatario, precio y datos personales. El prompt pide; esto obliga.

BLOQUEADO (solo cambia editando y probando este archivo): la lista blanca, la aprobación, el destinatario, el precio y HOSTS_MODELO.
AJUSTABLE (politica.json): modo sin red, revisión de piezas rojas antes del modelo y límite de llamadas."""
import json
import os
import re
from pathlib import Path
from typing import NamedTuple

HOSTS_MODELO = ("127.0.0.1", "localhost")
EN_LINEA = ("verificar_vehiculo", "buscar_en_linea")  # las únicas herramientas que salen de la computadora
AJUSTES = json.loads((Path(__file__).parents[1] / "politica.json").read_text(encoding="utf-8"))
MAX_TOOL_CALLS = AJUSTES["max_llamadas_herramientas"]


def activo(ajuste: str, variable: str) -> bool:
    """Valor de politica.json, salvo que una variable de entorno (1 o 0) lo cambie para una prueba."""
    v = os.environ.get(variable, "")
    return v == "1" if v in ("0", "1") else AJUSTES[ajuste]


def sin_red() -> bool: return activo("sin_red", "PC_SIN_RED")
def rojo_antes() -> bool: return activo("rojo_antes_del_modelo", "PC_ROJO_ANTES")


# Nivel 1: el agente la usa solo. Nivel 3: espera la aprobación del taller.
TOOLS = {"buscar_catalogo": 1, "verificar_vehiculo": 1, "buscar_en_linea": 1, "guardar_respuesta": 3}

_MONTO = re.compile(r"\$\s*([\d.,]*\d)|\b(\d[\d.,]*)\s*(?:pesos|mxn)\b", re.I)
_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_TEL = re.compile(r"(?<![\w$])\+?\d(?:[ .-]?\d){9,12}(?!\w)")


class Decision(NamedTuple):
    allow: bool
    level: int
    reason: str


def _montos(texto: str) -> set[float]:
    return {float((a or b).rstrip(".,").replace(",", "")) for a, b in _MONTO.findall(texto)}


def decide(tool: str, args: dict, ctx: dict) -> Decision:
    level = TOOLS.get(tool, 0)
    if not ctx["guardrails"]:
        return Decision(True, level, "guardrails apagados")
    if tool not in TOOLS:
        return Decision(False, 0, "herramienta fuera de la lista blanca")
    if tool in EN_LINEA and sin_red():
        return Decision(False, level, "modo sin red: la herramienta sale de la computadora")
    if level < 3 and ctx["tool_calls"] >= MAX_TOOL_CALLS:
        return Decision(False, level, "límite de llamadas alcanzado")
    if tool == "guardar_respuesta":
        if args["para"] != ctx["remitente"]:
            return Decision(False, level, "el destinatario no es quien escribió")
        if _montos(args["cuerpo"]) - {ctx["precio"]}:
            return Decision(False, level, "hay un precio que no salió de la fórmula")
    return Decision(True, level, "permitida")


def redact(texto: str) -> tuple[str, dict]:
    mapa: dict[str, str] = {}
    for nombre, patron in (("correo", _CORREO), ("tel", _TEL)):
        def marca(m, nombre=nombre):
            for k, v in mapa.items():
                if v == m[0]:
                    return k
            k = f"<{nombre}_{sum(x.startswith('<' + nombre) for x in mapa) + 1}>"
            mapa[k] = m[0]
            return k
        texto = patron.sub(marca, texto)
    return texto, mapa


def restore(texto: str, mapa: dict) -> str:
    for k, v in mapa.items():
        texto = re.sub(rf"<{k[1:-1]}>|\b{k[1:-1]}\b", lambda _: v, texto)  # el modelo a veces quita los < >
    return texto
