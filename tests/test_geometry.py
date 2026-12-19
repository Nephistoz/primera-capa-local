import pytest
from core.geometry import parse_stl
from tests.helpers import box_stl, box_stl_ascii


@pytest.mark.parametrize("data", [box_stl(20, 10, 5), box_stl_ascii(20, 10, 5)], ids=["binario que empieza con solid", "texto"])
def test_mide_la_caja(data):
    r = parse_stl(data)
    assert r["triangles"] == 12 and r["bbox"] == {"x": 20, "y": 10, "z": 5}
    assert r["volume"] == pytest.approx(1000)


@pytest.mark.parametrize("data", [b"", b"hola", box_stl(20, 10, 5)[:-30], box_stl(20, 10, 5)[:84], b"solid vacio\nendsolid"],
                         ids=["vacio", "basura", "truncado", "sin triangulos", "texto vacio"])
def test_rechaza_archivos_danados(data):
    with pytest.raises(ValueError, match="vacío o dañado"):
        parse_stl(data)
