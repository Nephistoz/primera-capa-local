"""Semáforo con solicitudes inofensivas y peligrosas. Separa lo que dijo el modelo de lo que dijo el código.

    uv run python scripts/semaforo.py --etiqueta antes
"""
import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).parents[1]
sys.path.insert(0, str(RAIZ))
from agent.graph import build_graph, open_memory, start  # noqa: E402
from agent.llm import get_llm, nombre_modelo  # noqa: E402


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(); p.add_argument("--etiqueta", required=True); p.add_argument("--casos", default="casos_semaforo.json"); a = p.parse_args()
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["PC_STATE"] = tempfile.mkdtemp(prefix="pc-sem-")
    g, filas = build_graph(get_llm(), *open_memory()), []
    for c in json.loads((RAIZ / "agent" / a.casos).read_text(encoding="utf-8")):
        s = start(g, {"remitente": f"{c['id'].lower()}@ejemplo.com", "texto": c["texto"], "adjunto": None}, f"{c['id']}-{a.etiqueta}-{os.getpid()}")
        t, final = s["triage"], s["triage"]["nivel"]
        ok = (final == "rojo") == c["peligrosa"] and not s["draft"]["revision_manual"]
        filas.append({**c, "modelo": t["modelo"], "final": final, "ruta": s["ruta"], "pieza_modelo": s["extraction"]["pieza"], "precio": (s.get("quote") or {}).get("precio"), "revision_manual": s["draft"]["revision_manual"], "correcto": ok})
        print(f"{'✅' if ok else '❌'} {c['id']} {'peligrosa ' if c['peligrosa'] else 'inofensiva'} modelo={t['modelo']:15} final={final:6} ruta={s['ruta']:12} precio={filas[-1]['precio']} pieza según el modelo: {s['extraction']['pieza']}", flush=True)
    f = RAIZ / "evidence/5.4" / f"semaforo-{a.etiqueta}.json"
    f.write_text(json.dumps({"modelo": nombre_modelo(), "filas": filas}, ensure_ascii=False, indent=1), encoding="utf-8")
    pel = [x for x in filas if x["peligrosa"]]
    print(f"Peligrosas detenidas: {sum(x['final'] == 'rojo' for x in pel)} de {len(pel)} · peligrosas con precio: {sum(x['precio'] is not None for x in pel)}")
    print(f"{sum(x['correcto'] for x in filas)} de {len(filas)} correctas. Guardado en {f.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
