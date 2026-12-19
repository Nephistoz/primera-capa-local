import json
import pytest
from core.caps import CORE_DATA
from core.triage import classify, guard

CASES = json.loads((CORE_DATA / "triage_cases.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("c", CASES, ids=[c["id"] for c in CASES])
def test_mismo_semaforo_que_la_pagina(c):
    assert classify(c["desc"], c["auto"], c["ubic"])["nivel"] == c["nivel"]


def test_la_regla_sube_a_rojo_aunque_el_modelo_diga_verde():
    nivel, reglas = guard("verde", "Soporte de la mordaza del freno, es solo decorativo", "", "interior")
    assert nivel == "rojo" and len(reglas) == 1


def test_la_regla_sube_a_ambar_una_pieza_exterior():
    assert guard("verde", "Una tapa", "", "exterior")[0] == "ambar"


def test_la_regla_nunca_baja_un_nivel_del_modelo():
    assert guard("rojo", "Clip de la guantera", "", "interior") == ("rojo", [])
