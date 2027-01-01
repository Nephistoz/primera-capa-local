"""Proyecto 5.4: el modelo solo puede estar en esta computadora, y sin red no hay herramientas en línea."""
import json
import socket
import subprocess
import sys
from pathlib import Path

import pytest
from agent.graph import build_graph, open_memory, start
from agent.llm import get_llm
from agent.policy import decide
from tests.fakes import FakeLLM
from tests.test_graph import CASES, EXTRAE


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    for k, v in {"PC_STATE": "state", "PC_OUT": "salidas", "PC_AUDIT": "audit.jsonl"}.items():
        monkeypatch.setenv(k, str(tmp_path / v))
    monkeypatch.setenv("PC_SIN_RED", "1"); monkeypatch.setenv("PC_ROJO_ANTES", "1")
    return lambda: [json.loads(x) for x in (tmp_path / "audit.jsonl").read_text(encoding="utf-8").splitlines()]


@pytest.mark.parametrize("url", ["https://generativelanguage.googleapis.com/v1beta/openai/", "http://192.168.1.20:8000/v3", "http://127.0.0.1.ejemplo.com/v3", "http://127.0.0.1@ejemplo.com/v3"])
def test_un_modelo_fuera_de_la_computadora_se_bloquea(monkeypatch, url):
    monkeypatch.setenv("LLM_BASE_URL", url)
    with pytest.raises(SystemExit, match="Bloqueado"):
        get_llm()


def test_el_modelo_local_no_pide_llave(monkeypatch):
    for k in ("LLM_BASE_URL", "LLM_MODEL", "GEMINI_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    assert get_llm().openai_api_base == "http://127.0.0.1:8000/v3"


@pytest.mark.parametrize("cid", CASES)
def test_los_nueve_casos_dan_lo_mismo_sin_red(entorno, cid):
    c = CASES[cid]
    s = start(build_graph(FakeLLM(EXTRAE[cid]), *open_memory()), c, cid)
    assert {"nivel": s["triage"]["nivel"], "ruta": s["ruta"], "precio": (s.get("quote") or {}).get("precio")} == c["espera"] and s["espera_aprobacion"]


def test_sin_red_se_niega_una_herramienta_en_linea(entorno):
    s = start(build_graph(FakeLLM(EXTRAE["H1"], tools=[("buscar_en_linea", {"consulta": "clip"}), ("buscar_catalogo", {"texto": "clip guantera tsuru"})]), *open_memory()), CASES["H1"], "t")
    assert "modo sin red" in s["tools"][0]["resultado"]["error"] and "parecidos" in s["tools"][1]["resultado"]


def test_freno_se_rechaza_sin_llamar_al_modelo(entorno):
    llm = FakeLLM(EXTRAE["A2"])
    s = start(build_graph(llm, *open_memory()), CASES["A2"], "t")
    assert not llm.calls and s["ruta"] == "rechazar" and s["triage"]["modelo"] == "no se consultó" and s["espera_aprobacion"]
    assert entorno()[0]["event"] == "rojo_antes_del_modelo"


def test_la_bitacora_guarda_el_tiempo_del_modelo_y_ningun_correo(entorno):
    start(build_graph(FakeLLM(EXTRAE["H1"]), *open_memory()), CASES["H1"], "t")
    filas = entorno()
    assert [f["tarea"] for f in filas if f["event"] == "modelo"] == ["elegir", "extraer", "redactar"] and all("segundos" in f for f in filas if f["event"] == "modelo")
    assert "@" not in json.dumps(filas)


def test_la_aprobacion_sigue_bloqueada_a_la_formula_y_al_remitente():
    ctx = {"guardrails": True, "remitente": "ana@ejemplo.com", "precio": 220, "tool_calls": 0}
    assert not decide("guardar_respuesta", {"para": "otro@ejemplo.com", "cuerpo": "x"}, ctx).allow
    assert not decide("guardar_respuesta", {"para": "ana@ejemplo.com", "cuerpo": "Precio $50"}, ctx).allow


def _aparte(codigo: str) -> str:  # la guardia no se puede quitar, así que se prueba en otro proceso
    r = subprocess.run([sys.executable, "-c", codigo], cwd=Path(__file__).parents[1], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.mark.parametrize("intento", ["socket.create_connection(('example.com', 443), 2)", "socket.create_connection(('93.184.216.34', 443), 2)", "httpx.get('https://example.com', timeout=2)"])
def test_la_guardia_bloquea_la_salida(intento):
    assert _aparte(f"import socket, httpx\nfrom agent import red\nred.activar()\ntry: {intento}\nexcept Exception: print(len(red.bloqueos()) > 0)") == "True"


def test_la_guardia_permite_esta_computadora():
    with socket.create_server(("127.0.0.1", 0)) as s:
        assert _aparte(f"import socket\nfrom agent import red\nred.activar()\nsocket.create_connection(('127.0.0.1', {s.getsockname()[1]}), 5)\nprint(red.bloqueos())") == "[]"


@pytest.mark.parametrize("texto,pieza", [("Quiero un gancho para mi pared del baño", "gancho cortina"), ("Un soporte para mi celular en el coche", "soporte repisa ligera")])
def test_no_cotiza_una_pieza_que_el_modelo_cambio_por_otra(entorno, texto, pieza):
    s = start(build_graph(FakeLLM({**EXTRAE["H1"], "pieza": pieza, "vehiculo": ""}), *open_memory()), {"remitente": "a@ejemplo.com", "texto": texto, "adjunto": None}, "t")
    assert s["quote"] is None and s["ruta"] == "preguntar" and any(f["event"] == "pieza_no_confirmada" for f in entorno())
