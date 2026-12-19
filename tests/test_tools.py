import httpx
import pytest
from agent import tools


def test_catalogo_encuentra_el_clip():
    assert tools.buscar_catalogo.invoke({"texto": "clip guantera tsuru"})["parecidos"][0]["id"] == "CAT-001"


@pytest.mark.parametrize("t,args", [(tools.buscar_catalogo, {"texto": ""}), (tools.verificar_vehiculo, {"marca": "", "modelo": "x"}),
                                    (tools.verificar_vehiculo, {"marca": "../../etc", "modelo": "x"}), (tools.buscar_en_linea, {"consulta": ""})])
def test_entrada_malformada_da_un_error_y_no_truena(t, args):
    assert "error" in t.invoke(args)


def test_vehiculo_en_el_registro(monkeypatch):
    monkeypatch.setattr(tools, "_get_models", lambda marca: ["Sentra", "Versa"])
    assert tools.verificar_vehiculo.invoke({"marca": "Nissan", "modelo": "sentra"})["encontrado"] is True
    r = tools.verificar_vehiculo.invoke({"marca": "Nissan", "modelo": "Tsuru"})
    assert r["encontrado"] is False and "México" in r["nota"]


def test_servicio_caido_da_un_error_y_no_truena(monkeypatch):
    def cae(*a): raise httpx.ConnectTimeout("sin red")
    async def cae_async(*a): raise httpx.ConnectTimeout("sin red")
    monkeypatch.setattr(tools, "_get_models", cae); monkeypatch.setattr(tools, "_exa", cae_async)
    assert "error" in tools.verificar_vehiculo.invoke({"marca": "Nissan", "modelo": "Sentra"})
    assert "error" in tools.buscar_en_linea.invoke({"consulta": "clip guantera"})
