"""¿Lo podemos fabricar? Tamaño contra las camas y material contra el lugar. Igual que web/js/feasibility.js."""
import math


def feasibility(bbox: dict | None, ubic: str, material: str | None, caps: dict) -> dict:
    if ubic == "tablero" and not any(m["available"] and (m["max_temp_c"] or 0) >= 85 for m in caps["materials"].values()):
        return {"status": "no_material", "printer": None,
                "reason": "Una pieza al sol directo del tablero necesita ASA, un material que todavía no imprimimos. La anotamos para cuando lo tengamos."}
    if not bbox:
        return {"status": "ok", "printer": None, "reason": ""}
    part = sorted((bbox["x"], bbox["y"], bbox["z"]), reverse=True)
    for key in ("A1", "ENDER"):
        printer = caps["printers"][key]
        if all(d <= b for d, b in zip(part, sorted(printer["bed_mm"], reverse=True))):
            return {"status": "ok", "printer": key, "reason": f"Cabe en la {printer['name']}."}
    size = "×".join(f"{round(bbox[k], 1):g}" for k in "xyz")
    return {"status": "no_cabe", "printer": None,
            "reason": f"La pieza mide {size} mm y no cabe en nuestras impresoras (máximo 220×220×270 mm). Podemos dividirla en partes o anotarla para cuando tengamos una impresora más grande."}


def _r2(v: float) -> float:
    return math.floor(v * 100 + 0.5) / 100  # redondea como Math.round, no al par


def estimate_from_volume(volume_mm3: float, material: str, printer: str, caps: dict) -> dict:
    m = caps["materials"].get(material) or caps["materials"]["PETG"]
    p = caps["printers"].get(printer) or caps["printers"]["A1"]
    gramos = volume_mm3 / 1000 * m["density_g_cm3"] * caps["estimate"]["fill_factor"]
    return {"gramos": _r2(gramos), "horas": _r2(gramos / p["g_per_hour"])}


def units_warning(bbox: dict, caps: dict) -> bool:
    return max(bbox["x"], bbox["y"], bbox["z"]) < caps["estimate"]["min_part_mm"]
