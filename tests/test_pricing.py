"""El precio de Python y el de la página salen de los mismos casos (core/data/price_cases.json)."""
import json
import pytest
from core.caps import CORE_DATA, load_caps, with_pricing
from core.pricing import quote

CASES = json.loads((CORE_DATA / "price_cases.json").read_text(encoding="utf-8"))
REPETIDO = next(c["est"] for c in CASES if c["id"] == "clip_repeticion")


@pytest.mark.parametrize("c", CASES, ids=[c["id"] for c in CASES])
def test_mismo_precio_que_la_pagina(c):
    caps = with_pricing(load_caps(), c["pricing_overrides"])
    q = quote(c["est"], c["qty"], caps)
    assert q["precio"] == c["precio"]
    assert q["costo"] == pytest.approx(c["costo"], abs=0.01)


@pytest.mark.parametrize("qty", [0, "", None, "dos"])
def test_cantidad_invalida_cuenta_como_una_pieza(qty):
    assert quote(REPETIDO, qty, load_caps())["precio"] == 220


def test_material_sin_precio_se_cotiza_como_petg():
    caps = load_caps()
    assert quote({**REPETIDO, "material": "ASA"}, 1, caps)["costo"] == quote(REPETIDO, 1, caps)["costo"]


def test_cambiar_la_regla_no_altera_la_configuracion_original():
    caps = load_caps()
    with_pricing(caps, {"margin": 0.2})
    assert caps["pricing"]["margin"] == 0.40
