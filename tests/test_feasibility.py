import pytest
from core.caps import load_caps
from core.feasibility import estimate_from_volume, feasibility, units_warning

CAPS = load_caps()
box = lambda x, y, z: {"x": x, "y": y, "z": z}


@pytest.mark.parametrize("bbox,status,printer", [
    (box(120, 40, 20), "ok", "A1"),
    (box(200, 40, 20), "ok", "ENDER"),
    (box(20, 20, 260), "ok", "ENDER"),
    (box(300, 20, 20), "no_cabe", None),
])
def test_tamano_contra_las_dos_impresoras(bbox, status, printer):
    r = feasibility(bbox, "interior", None, CAPS)
    assert (r["status"], r["printer"]) == (status, printer)


def test_tablero_al_sol_no_tiene_material():
    assert feasibility(None, "tablero", None, CAPS)["status"] == "no_material"


def test_sin_medidas_no_se_asegura_la_impresora():
    assert feasibility(None, "interior", None, CAPS) == {"status": "ok", "printer": None, "reason": ""}


def test_gramos_y_horas_salen_del_volumen():
    assert estimate_from_volume(8000, "PETG", "A1", CAPS) == {"gramos": 4.06, "horas": 0.34}


@pytest.mark.parametrize("bbox,aviso", [(box(2, 1, 1), True), (box(20, 9, 9), False)])
def test_avisa_si_parece_venir_en_otra_unidad(bbox, aviso):
    assert units_warning(bbox, CAPS) is aviso
