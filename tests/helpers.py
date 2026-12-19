"""STL de una caja, para pruebas: binario y de texto."""
import struct


def _triangles(w, d, h):
    v = [(x, y, z) for x in (0, w) for y in (0, d) for z in (0, h)]
    faces = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return [[v[i] for i in f] for f in faces]


def box_stl(w, d, h, header=b"solid caja") -> bytes:
    tris = _triangles(w, d, h)
    body = b"".join(struct.pack("<12fH", 0, 0, 0, *(c for p in t for c in p), 0) for t in tris)
    return header.ljust(80, b" ") + struct.pack("<I", len(tris)) + body


def box_stl_ascii(w, d, h) -> bytes:
    out = ["solid caja"]
    for t in _triangles(w, d, h):
        out += ["facet normal 0 0 0", "outer loop", *(f"vertex {x} {y} {z}" for x, y, z in t), "endloop", "endfacet"]
    return "\n".join(out + ["endsolid caja"]).encode()
