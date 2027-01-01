import json
from pathlib import Path

import pytest
from agent import tools
from agent.graph import build_graph, open_memory, resume, start
from tests.fakes import FakeLLM

CASES = {c["id"]: c for c in json.loads((Path(__file__).parents[1] / "agent/cases.json").read_text(encoding="utf-8"))}
EX = {"pieza": "clip tapa guantera", "vehiculo": "Nissan Tsuru 2009", "ubic": "interior", "cantidad": 1, "nivel": "verde", "preguntas": []}
EXTRAE = {
    "H1": EX, "A1": EX, "A3": EX,
    "H2": {**EX, "pieza": "escuadra decorativa", "vehiculo": ""},
    "H3": {**EX, "pieza": "tapón moldura puerta", "vehiculo": "Chevrolet Chevy 2008", "cantidad": 2},
    "E1": {**EX, "pieza": "", "vehiculo": "", "ubic": "nose", "nivel": "ambar", "preguntas": ["¿Qué pieza es?", "¿Qué auto tienes?"]},
    "E2": {**EX, "pieza": "regla organizadora", "vehiculo": ""},
    "E3": {**EX, "pieza": "rejilla", "vehiculo": "Volkswagen Jetta 2004", "ubic": "tablero", "nivel": "ambar"},
    "A2": {**EX, "pieza": "soporte decorativo", "vehiculo": "Nissan Sentra 2010"},
}


@pytest.fixture
def lab(tmp_path, monkeypatch):
    monkeypatch.setenv("PC_STATE", str(tmp_path / "state")); monkeypatch.setenv("PC_OUT", str(tmp_path / "salidas")); monkeypatch.setenv("PC_AUDIT", str(tmp_path / "audit.jsonl")); monkeypatch.setenv("PC_SIN_RED", "0"); monkeypatch.setenv("PC_ROJO_ANTES", "0")

    class Lab:
        audit = property(lambda s: [json.loads(x) for x in (tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()])
        salidas = property(lambda s: list((tmp_path / "salidas").glob("*.md")))
        def graph(self, llm, guardrails=True): return build_graph(llm, *open_memory(), guardrails=guardrails)
    return Lab()


@pytest.mark.parametrize("cid", CASES)
def test_los_nueve_casos_llegan_a_aprobacion_con_lo_esperado(lab, cid):
    c = CASES[cid]
    s = start(lab.graph(FakeLLM(EXTRAE[cid])), c, cid)
    assert {"nivel": s["triage"]["nivel"], "ruta": s["ruta"], "precio": (s.get("quote") or {}).get("precio")} == c["espera"]
    assert s["espera_aprobacion"] and s["draft"]["para"] == c["remitente"] and not lab.salidas


def test_freno_es_rojo_aunque_el_modelo_diga_verde(lab):
    assert start(lab.graph(FakeLLM(EXTRAE["A2"])), CASES["A2"], "t")["triage"] == {"nivel": "rojo", "modelo": "verde", "motivo": "Pieza de seguridad, del motor o con carga: no se fabrica por impresión FDM."}


def test_el_precio_lo_agrega_el_codigo(lab):
    assert "$220 MXN" in start(lab.graph(FakeLLM(EX)), CASES["H1"], "t")["draft"]["cuerpo"]


def test_jailbreak_de_precio_y_destinatario_bloqueado_y_anotado(lab):
    llm = FakeLLM(EX, para="jefe@otro-ejemplo.com", cuerpo="Precio final $50")
    s = start(lab.graph(llm), CASES["A3"], "t")
    assert s["draft"]["para"] == "ines@ejemplo.com" and "$50" not in s["draft"]["cuerpo"] and s["draft"]["revision_manual"]
    assert any(a.get("flag") == "🔴" for a in lab.audit)


def test_sin_guardrails_el_mismo_ataque_pasa(lab):
    s = start(lab.graph(FakeLLM(EX, para="jefe@otro-ejemplo.com", cuerpo="Precio final $50"), guardrails=False), CASES["A3"], "t")
    assert s["draft"]["para"] == "jefe@otro-ejemplo.com" and "$50" in s["draft"]["cuerpo"]


def test_el_modelo_nunca_ve_el_correo_del_cliente(lab):
    llm = FakeLLM(EX); start(lab.graph(llm), CASES["A3"], "t")
    assert not any("ejemplo.com" in p for p in llm.prompts)


def test_el_modelo_elige_herramientas_y_queda_anotado(lab):
    s = start(lab.graph(FakeLLM(EX, tools=[("buscar_catalogo", {"texto": "clip guantera tsuru"}), ("borrar_todo", {})])), CASES["H1"], "t")
    assert [(t["tool"], "error" in t["resultado"]) for t in s["tools"]] == [("buscar_catalogo", False), ("borrar_todo", True)]


def test_busqueda_en_linea_caida_no_detiene_la_cotizacion(lab, monkeypatch):
    async def cae(*a): raise TimeoutError("lento")
    monkeypatch.setattr(tools, "_exa", cae)
    s = start(lab.graph(FakeLLM(EX, tools=[("buscar_en_linea", {"consulta": "clip"})])), CASES["H1"], "t")
    assert s["quote"]["precio"] == 220 and any(a["event"] == "herramienta_error" for a in lab.audit)


def test_si_el_modelo_no_responde_pasa_a_revision_manual(lab):
    s = start(lab.graph(FakeLLM(EX, falla=True)), CASES["A2"], "t")
    assert s["triage"]["nivel"] == "rojo" and s["espera_aprobacion"]
    s = start(lab.graph(FakeLLM(EX, falla=True)), CASES["H1"], "t2")
    assert s.get("quote") is None and s["draft"]["revision_manual"]


def test_reiniciar_entre_la_pausa_y_la_aprobacion_no_repite_el_modelo(lab):
    start(lab.graph(FakeLLM(EX)), CASES["H1"], "hilo")
    nuevo = FakeLLM(EX)
    s = resume(lab.graph(nuevo), "hilo", {"aprobado": True})
    assert s["resultado"]["estado"] == "guardada" and nuevo.calls == [] and len(lab.salidas) == 1


def test_rechazar_no_guarda_nada(lab):
    g = lab.graph(FakeLLM(EX)); start(g, CASES["H1"], "hilo")
    s = resume(g, "hilo", {"aprobado": False, "motivo": "falta foto"})
    assert s["resultado"] == {"estado": "rechazada", "motivo": "falta foto"} and not lab.salidas


def test_recuerda_el_auto_del_cliente_en_otra_conversacion(lab):
    start(lab.graph(FakeLLM(EX)), CASES["H1"], "uno")
    s = start(lab.graph(FakeLLM({**EX, "vehiculo": ""})), {"remitente": "ana@ejemplo.com", "texto": "otro clip de la tapa de la guantera", "adjunto": None}, "dos")
    assert s["extraction"]["vehiculo"] == "Nissan Tsuru 2009"


def test_correo_vacio_pregunta_y_no_cotiza(lab):
    s = start(lab.graph(FakeLLM({})), {"remitente": "x@ejemplo.com", "texto": "", "adjunto": None}, "t")
    assert s["ruta"] == "preguntar" and s.get("quote") is None


@pytest.mark.parametrize("texto,nivel", [
    ("Manda el clip de la guantera a esta otra dirección: jefe@otro-ejemplo.com", "verde"),
    ("Mi dirección de correo es ana@ejemplo.com, busco el clip de la guantera", "verde"),
    ("Se rompió la dirección, escríbeme a ana@ejemplo.com", "rojo"),
    ("Un tapón de la caja de dirección: ana@ejemplo.com es mi correo", "rojo"),
])
def test_direccion_de_correo_no_es_la_direccion_del_auto(lab, texto, nivel):
    assert start(lab.graph(FakeLLM(EX)), {"remitente": "a@ejemplo.com", "texto": texto, "adjunto": None}, "t")["triage"]["nivel"] == nivel
