"""Corre el agente desde la terminal. Ejemplos en el README."""
import argparse
import json
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv

from agent.graph import build_graph, open_memory, resume, start
from agent.llm import get_llm

CASES = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))


def trace(caso: str, tipo: str, guardrails: bool) -> dict:
    g = "on" if guardrails else "off"
    return {"run_name": f"primera-capa {caso}", "tags": [f"tipo:{tipo}", f"caso:{caso}", f"guardrails:{g}"], "metadata": {"caso": caso, "guardrails": g, "version": "4.4"}}


def show(s: dict, thread: str) -> None:
    for t in s.get("tools", []):
        print(f"🔧 {t['tool']} {json.dumps(t['args'], ensure_ascii=False)}\n   → {json.dumps(t['resultado'], ensure_ascii=False)[:260]}")
    t = s["triage"]
    print(f"🚦 {t['nivel']} (el modelo dijo {t['modelo']}): {t['motivo']}")
    print(f"➡️  ruta: {s['ruta']}")
    d = s["draft"]
    print(f"\nPara: {d['para']}{'   ⚠️ revisión manual' if d['revision_manual'] else ''}\n{d['cuerpo']}\n")
    if s["espera_aprobacion"]:
        print(f"⏸️  Espera tu aprobación:\n   uv run python -m agent.run --resume {thread} --approve\n   uv run python -m agent.run --resume {thread} --reject \"motivo\"")
    else:
        print("Resultado:", json.dumps(s["resultado"], ensure_ascii=False))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv()
    p = argparse.ArgumentParser()
    que = p.add_mutually_exclusive_group(required=True)
    que.add_argument("--case", choices=[c["id"] for c in CASES]); que.add_argument("--text"); que.add_argument("--resume", metavar="HILO")
    p.add_argument("--from", dest="remitente", default="cliente@ejemplo.com"); p.add_argument("--thread")
    p.add_argument("--guardrails", choices=["on", "off"], default="on")
    si = p.add_mutually_exclusive_group(); si.add_argument("--approve", action="store_true"); si.add_argument("--reject", metavar="MOTIVO")
    a = p.parse_args()
    if a.resume and not (a.approve or a.reject):
        p.error("--resume necesita --approve o --reject")
    on = a.guardrails == "on"
    graph = build_graph(None if a.resume else get_llm(), *open_memory(), guardrails=on)
    if a.resume:
        return show(resume(graph, a.resume, {"aprobado": a.approve, "motivo": a.reject or ""}, trace(a.resume, "aprobacion", on)), a.resume)
    caso = next((c for c in CASES if c["id"] == a.case), None) or {"id": "libre", "tipo": "libre", "remitente": a.remitente, "texto": a.text, "adjunto": None}
    thread = a.thread or f"{caso['id']}-{uuid.uuid4().hex[:6]}"
    show(start(graph, caso, thread, trace(caso["id"], caso["tipo"], on)), thread)


if __name__ == "__main__":
    main()
