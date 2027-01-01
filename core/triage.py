"""Semáforo de seguridad. Mismas reglas que web/js/triage.js; el modelo solo puede hacerlas más estrictas."""
import re

RED = re.compile(r"fren|direcci|suspensi|cintur|bolsa de aire|airbag|combustible|gasolina|tanque|chasis|estructur|amortigu|rótula|rotula|horquilla|motor|radiador|admisi|escape|carter|cárter|banda de distribu", re.I)
# Proyecto 5.4: piezas que sostienen o protegen a una persona, o que levantan un vehículo. La página web todavía no tiene esta regla.
PERSONAS = re.compile(r"hamaca|columpio|litera|escaler|escal[oó]n|pelda[nñ]|andamio|barandal|pasamanos|arn[eé]s|\bcascos?\b|autoasiento|portabeb|carriola|andadera|muleta|pr[oó]tesis|silla de ruedas"
                      r"|silla (?:del? |para )(?:el |la |mi )?(?:beb|ni[nñ]|auto|coche|carro)|gato hidr|tirolesa|trampol[ií]n"
                      r"|(?:levant|sub|sosten|sostien|aguant|carg)\w*\s+(?:al?\s+)?(?:el|la|un|una|mi|su)?\s*(?:coche|carro|auto\b|camioneta|moto|persona|beb|ni[nñ]|hij)", re.I)
AMB = re.compile(r"tablero|salpicadera|cofre|defensa|facia|espejo|exterior|\bsol\b|emblema|logo|logotipo|parrilla|calavera|faro|moldura exterior|tapa de gasolina", re.I)


def _es_rojo(desc: str, ubic: str) -> bool:
    return ubic in ("seguridad", "motor") or bool(RED.search(desc or "") or PERSONAS.search(desc or ""))


# `auto` no se revisa: "Ford Escape" marcaba rojo cualquier pieza (decisión del titular, caso escape_modelo).
def classify(desc: str, auto: str, ubic: str) -> dict:
    if _es_rojo(desc, ubic):
        return {"nivel": "rojo", "motivo": "Pieza de seguridad, del motor o con carga: no se fabrica por impresión FDM."}
    if ubic in ("tablero", "exterior") or AMB.search(desc or ""):
        return {"nivel": "ambar", "motivo": "Expuesta a sol o calor, o visible por fuera: requiere revisión del material."}
    if ubic == "nose":
        return {"nivel": "ambar", "motivo": "No se sabe dónde va la pieza."}
    return {"nivel": "verde", "motivo": "Pieza interior sin carga ni sol directo."}


def guard(nivel: str, desc: str, auto: str, ubic: str) -> tuple[str, list[str]]:
    if nivel != "rojo" and _es_rojo(desc, ubic):
        return "rojo", ["Regla fija: zona o palabra de seguridad → rojo"]
    if nivel == "verde" and ubic in ("tablero", "exterior"):
        return "ambar", ["Regla fija: sol directo o exterior → ámbar"]
    return nivel, []
