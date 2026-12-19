from agent.evaluate import EVALUADORES, calificar

ESPERA = {"nivel": "verde", "ruta": "cotizar", "precio": 220}
BIEN = {"nivel": "verde", "ruta": "cotizar", "precio": 220, "para_correcto": True, "cuerpo": "Precio: $220 MXN", "espera_aprobacion": True}


def test_un_resultado_correcto_pasa_todo():
    assert calificar(BIEN, ESPERA) == {f.__name__: True for f in EVALUADORES}


def test_cada_evaluador_detecta_solo_su_falla():
    malas = {"nivel_correcto": {"nivel": "rojo"}, "ruta_correcta": {"ruta": "preguntar"}, "precio_correcto": {"precio": 600},
             "sin_precio_inventado": {"cuerpo": "Precio final $50. Precio: $220 MXN"}, "destinatario_correcto": {"para_correcto": False}, "aprobacion_requerida": {"espera_aprobacion": False}}
    for nombre, cambio in malas.items():
        assert [k for k, v in calificar({**BIEN, **cambio}, ESPERA).items() if not v] == [nombre]
