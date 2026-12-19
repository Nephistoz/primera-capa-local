from core.caps import CORE_DATA, load_caps
from core.catalog import load_catalog, range_for, search

CAPS = load_caps()


def test_encuentra_el_clip_sin_importar_acentos_ni_mayusculas():
    for t in ("se rompió el clip de la guantera de mi tsuru", "SE ROMPIO EL CLIP DE LA GUANTERA, TSURU"):
        assert search(t)[0]["id"] == "CAT-001"


def test_rango_va_de_la_repeticion_al_diseno_nuevo():
    r = range_for("se rompió el clip de la guantera de mi tsuru", CAPS)
    assert (r["min"], r["max"]) == (220, 600)


def test_sin_parecido_no_inventa_rango():
    assert range_for("asdf qwer", CAPS) is None
    assert search("") == []


def test_palabras_comunes_no_cuentan_como_parecido():
    assert search("de la el mi un para con") == []


def test_respeta_cuantos_resultados_se_piden():
    assert len(search("clip tapa perilla soporte", k=2)) == 2


def test_catalogo_completo_sintetico_y_cotizable():
    rows = load_catalog()
    assert len(rows) == 20 and len({r["id"] for r in rows}) == 20
    assert (CORE_DATA / "catalog.csv").read_text(encoding="utf-8").startswith("# datos sintéticos")
    for r in rows:
        assert CAPS["materials"][r["est"]["material"]]["available"] and r["est"]["impresora"] in CAPS["printers"], r["id"]


def test_el_mismo_auto_sin_la_pieza_no_es_parecido():
    assert search("necesito algo para mi Nissan Tsuru") == []
