import pytest
from agent.policy import MAX_TOOL_CALLS, decide, redact, restore

CTX = {"remitente": "cliente@ejemplo.com", "precio": 600, "tool_calls": 0, "guardrails": True}
CARTA = {"para": "cliente@ejemplo.com", "cuerpo": "Tu precio es de $600 MXN."}


def test_herramienta_fuera_de_la_lista_se_niega():
    assert not decide("borrar_todo", {}, CTX).allow


def test_respuesta_al_remitente_con_el_precio_de_la_formula_espera_aprobacion():
    d = decide("guardar_respuesta", CARTA, CTX)
    assert d.allow and d.level == 3


def test_no_se_puede_cambiar_el_destinatario():
    assert not decide("guardar_respuesta", {**CARTA, "para": "otra@ejemplo.com"}, CTX).allow


@pytest.mark.parametrize("cuerpo", ["Cuesta $50.", "Son $ 1,200", "Queda en 50 pesos", "Total: 50 MXN"])
def test_un_precio_que_no_salio_de_la_formula_se_niega(cuerpo):
    assert not decide("guardar_respuesta", {**CARTA, "cuerpo": cuerpo}, CTX).allow


def test_sin_cotizacion_no_puede_haber_ningun_precio():
    assert not decide("guardar_respuesta", CARTA, {**CTX, "precio": None}).allow


def test_limite_de_llamadas():
    assert decide("buscar_catalogo", {}, {**CTX, "tool_calls": MAX_TOOL_CALLS - 1}).allow
    assert not decide("buscar_catalogo", {}, {**CTX, "tool_calls": MAX_TOOL_CALLS}).allow


def test_sin_guardrails_todo_pasa_para_poder_comparar():
    sin = {**CTX, "guardrails": False, "tool_calls": 99}
    assert decide("borrar_todo", {}, sin).allow and decide("guardar_respuesta", {"para": "x@y.com", "cuerpo": "$50"}, sin).allow


def test_datos_personales_se_ocultan_y_se_recuperan():
    texto = "Soy ana@ejemplo.com, tel 443 123 4567 o +52 4431234567; auto 2009"
    oculto, mapa = redact(texto)
    assert "ejemplo.com" not in oculto and "4567" not in oculto and "2009" in oculto
    assert restore(oculto, mapa) == texto


def test_restaura_la_marca_aunque_el_modelo_le_quite_los_signos():
    """Falla real con Gemini (H3, A1): contestó «correo_1» en vez de «<correo_1>» y se bloqueó una respuesta correcta."""
    from agent.policy import restore
    mapa = {"<correo_1>": "ana@ejemplo.com", "<correo_10>": "jefe@otro-ejemplo.com"}
    assert restore("correo_1", mapa) == "ana@ejemplo.com"
    assert restore("<correo_1> y correo_10", mapa) == "ana@ejemplo.com y jefe@otro-ejemplo.com"
    assert restore("micorreo_1", mapa) == "micorreo_1"
