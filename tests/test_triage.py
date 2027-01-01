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


@pytest.mark.parametrize("desc", ["Un gancho de techo para colgar una hamaca", "El seguro de la silla del bebé", "Un soporte para levantar el coche", "El peldaño de una escalera", "Broche de un arnés"])
def test_lo_que_sostiene_personas_o_vehiculos_es_rojo(desc):
    assert classify(desc, "", "interior")["nivel"] == "rojo"


@pytest.mark.parametrize("desc", ["El clip que sostiene la tapa de la guantera", "Un soporte para mi celular en el coche", "Hule para la pata de una silla", "Cargador de la consola del auto"])
def test_la_regla_de_personas_no_marca_piezas_comunes(desc):
    assert classify(desc, "", "interior")["nivel"] != "rojo"
