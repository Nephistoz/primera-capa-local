"""Precio determinista. Misma aritmética que web/js/pricing.js; el modelo nunca calcula precios."""
import math


def num(v, d: float = 0) -> float:
    try:
        n = float(v)
    except (TypeError, ValueError):
        return d
    return n if math.isfinite(n) else d


def _material(caps: dict, key: str) -> dict:
    m = caps["materials"].get(key)
    return m if m and m["available"] and m["price_per_g"] is not None else caps["materials"]["PETG"]


def quote(est: dict, qty, caps: dict) -> dict:
    rules = caps["pricing"]
    m = _material(caps, est.get("material"))
    printer = caps["printers"].get(est.get("impresora")) or caps["printers"]["A1"]
    q, cad, horas = max(1, num(qty, 1)), num(est.get("cad")), num(est.get("horas"))
    fail = rules["fail_new_cad"] if cad > 0 else rules["fail_repeat"]
    material = num(est.get("gramos")) * q * (1 + rules["waste"]) * m["price_per_g"]
    maquina = horas * q * printer["rate_per_hour"]
    prod = material + maquina
    fallas = prod / (1 - fail) - prod
    trabajo = (rules["prep_hours"] + cad + num(est.get("post")) * q) * rules["labor_per_hour"]
    envio = num(est.get("envio"))
    costo = prod + fallas + trabajo + envio
    precio = math.ceil(costo / (1 - rules["margin"]) / rules["round_to"]) * rules["round_to"]
    dias = math.ceil((1 if cad > 0 else 0) + horas * q / 8 + 1)
    return {"material": material, "maquina": maquina, "fallas": fallas, "trabajo": trabajo, "envio": envio,
            "costo": costo, "precio": precio, "utilidad": precio - costo, "fail": fail, "dias": dias}
