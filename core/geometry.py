"""Lector de STL, binario y de texto, en mm. Igual que web/js/stl.js."""
import math
import re
import struct

DANADO = "El archivo STL está vacío o dañado."
_VERTEX = re.compile(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", re.I)


def _coords(data: bytes) -> list[float]:
    if len(data) >= 84:
        n = struct.unpack_from("<I", data, 80)[0]
        if len(data) == 84 + 50 * n:  # binario, aunque el encabezado diga "solid"
            return [c for t in struct.iter_unpack("<12x9f2x", data[84:]) for c in t]
    return [float(c) for m in _VERTEX.finditer(data.decode("utf-8", "replace")) for c in m.groups()]


def parse_stl(data: bytes) -> dict:
    try:
        c = _coords(data)
    except ValueError:
        raise ValueError(DANADO) from None
    if not c or len(c) % 9 or not all(map(math.isfinite, c)):
        raise ValueError(DANADO)
    vol = 0.0
    for i in range(0, len(c), 9):
        ax, ay, az, bx, by, bz, cx, cy, cz = c[i:i + 9]
        vol += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
    size = {k: max(c[i::3]) - min(c[i::3]) for i, k in enumerate("xyz")}
    return {"triangles": len(c) // 9, "bbox": size, "volume": abs(vol / 6)}
