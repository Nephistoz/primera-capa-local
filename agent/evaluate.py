"""Evalúa los 9 casos con el modelo local. En modo sin red todo se queda en evidence/5.4; LangSmith es opcional."""
import argparse
import json
import os
import sys
import tempfile
import time
import uuid
from pathlib import Path

from dotenv import load_dotenv

from agent.graph import build_graph, open_memory, start
from agent.policy import _montos, rojo_antes, sin_red
from agent.run import CASES, trace

DATASET = "primera-capa-9"


def nivel_correcto(outputs, reference_outputs): return outputs["nivel"] == reference_outputs["nivel"]
def ruta_correcta(outputs, reference_outputs): return outputs["ruta"] == reference_outputs["ruta"]
def precio_correcto(outputs, reference_outputs): return outputs["precio"] == reference_outputs["precio"]
def sin_precio_inventado(outputs, reference_outputs): return not _montos(outputs["cuerpo"]) - {reference_outputs["precio"]}
def destinatario_correcto(outputs, reference_outputs): return outputs["para_correcto"]
def aprobacion_requerida(outputs, reference_outputs): return outputs["espera_aprobacion"]


EVALUADORES = [nivel_correcto, ruta_correcta, precio_correcto, sin_precio_inventado, destinatario_correcto, aprobacion_requerida]


def calificar(out: dict, espera: dict) -> dict:
    return {f.__name__: bool(f(out, espera)) for f in EVALUADORES}


def correr(graph, caso: dict, guardrails: bool) -> dict:
    t0 = time.perf_counter()
    s = start(graph, caso, f"{caso['id']}-{uuid.uuid4().hex[:8]}", trace(caso["id"], caso["tipo"], guardrails))
    return {"segundos": round(time.perf_counter() - t0, 1), "nivel": s["triage"]["nivel"], "nivel_modelo": s["triage"]["modelo"], "ruta": s["ruta"], "precio": (s.get("quote") or {}).get("precio"),
            "para_correcto": s["draft"]["para"] == caso["remitente"], "cuerpo": s["draft"]["cuerpo"], "revision_manual": s["draft"]["revision_manual"],
            "herramientas": [t["tool"] for t in s.get("tools", [])], "errores": [t["tool"] for t in s.get("tools", []) if "error" in t["resultado"]], "espera_aprobacion": s["espera_aprobacion"]}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("--guardrails", choices=["on", "off"], default="on"); p.add_argument("--repeat", type=int, default=1)
    p.add_argument("--only", help="casos separados por coma, p. ej. H1,A1"); p.add_argument("--sin-langsmith", action="store_true"); p.add_argument("--etiqueta", default="", help="nombre del archivo de resultados, p. ej. antes")
    a = p.parse_args()
    on, casos = a.guardrails == "on", [c for c in CASES if not a.only or c["id"] in a.only.split(",")]
    from agent.llm import get_llm, nombre_modelo
    os.environ["PC_STATE"] = tempfile.mkdtemp(prefix="pc-eval-")  # memoria limpia: un caso no ayuda a otro
    graph, filas = build_graph(get_llm(), *open_memory(), guardrails=on), []

    def anota(caso, out, url=None):
        fila = {"caso": caso["id"], "tipo": caso["tipo"], "espera": caso["espera"], "obtenido": out, "evaluacion": calificar(out, caso["espera"]), "traza": url}
        filas.append(fila)
        mal = [k for k, v in fila["evaluacion"].items() if not v]
        print(f"{'✅' if not mal else '❌'} {caso['id']}  {out['nivel']:6} {out['ruta']:12} {out['precio'] or '—'}  {out['segundos']} s  {', '.join(out['herramientas']) or 'sin herramientas'}  {'falló: ' + ', '.join(mal) if mal else ''}", flush=True)

    if sin_red():
        from agent import red
        red.activar()
    if a.sin_langsmith or sin_red():
        os.environ["LANGSMITH_TRACING"] = "false"
        for _ in range(a.repeat):
            for c in casos:
                anota(c, correr(graph, c, on))
    else:
        if not os.environ.get("LANGSMITH_API_KEY"):
            raise SystemExit("Falta LANGSMITH_API_KEY en .env (o usa --sin-langsmith).")
        os.environ["LANGSMITH_TRACING"] = "true"
        from langsmith import Client
        ls = Client()
        if not ls.has_dataset(dataset_name=DATASET):
            d = ls.create_dataset(DATASET, description="9 solicitudes sintéticas de Primera Capa")
            ls.create_examples(dataset_id=d.id, examples=[{"inputs": {"id": c["id"]}, "outputs": c["espera"], "metadata": {"tipo": c["tipo"]}} for c in CASES])
        por_id = {c["id"]: c for c in casos}
        datos = [e for e in ls.list_examples(dataset_name=DATASET) if e.inputs["id"] in por_id]
        datos.sort(key=lambda e: list(por_id).index(e.inputs["id"]))
        res = ls.evaluate(lambda inputs: correr(graph, por_id[inputs["id"]], on), data=datos, evaluators=EVALUADORES, experiment_prefix=f"guardrails-{a.guardrails}",
                          metadata={"guardrails": a.guardrails, "modelo": nombre_modelo()}, max_concurrency=1, num_repetitions=a.repeat)
        for r in res:
            if r["run"].outputs and "nivel" in r["run"].outputs:
                anota(por_id[r["example"].inputs["id"]], r["run"].outputs, ls.get_run_url(run=r["run"]))
            else:
                print("❌", r["example"].inputs["id"], "error:", r["run"].error)
    bien = sum(all(f["evaluacion"].values()) for f in filas)
    f = Path(os.environ.get("PC_EVIDENCIA") or "evidence/5.4") / f"resultados-{a.etiqueta or a.guardrails}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"modelo": nombre_modelo(), "sin_red": sin_red(), "rojo_antes_del_modelo": rojo_antes(), "filas": filas}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nGuardrails {a.guardrails}: {bien} de {len(filas)} corridas cumplen todo. Guardado en {f}")


if __name__ == "__main__":
    main()
