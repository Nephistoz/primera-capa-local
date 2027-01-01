"""Guardia de salida: en modo sin red, este programa solo puede conectarse a esta computadora."""
import sys

PERMITIDOS = frozenset({"127.0.0.1", "::1", "localhost"})
_estado: dict = {"activa": False, "instalada": False, "bloqueos": []}


class SalidaBloqueada(OSError):
    """El programa intentó salir de esta computadora."""


def _vigilar(evento: str, args: tuple) -> None:
    if not _estado["activa"] or evento not in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
        return
    destino = args[0] if evento == "socket.getaddrinfo" else args[1]
    host = destino[0] if isinstance(destino, tuple) else destino
    host = host.decode() if isinstance(host, bytes) else host
    if host is not None and host not in PERMITIDOS:
        _estado["bloqueos"].append(str(host))
        raise SalidaBloqueada(f"Salida bloqueada: {host} no está en la lista permitida.")


def activar() -> None:
    """Gancho de auditoría de Python: una vez puesto no se puede quitar. No cubre a otros programas; por eso también se prueba sin Wi-Fi."""
    _estado["activa"] = True
    if not _estado["instalada"]:
        sys.addaudithook(_vigilar)
        _estado["instalada"] = True


def bloqueos() -> list[str]:
    return list(_estado["bloqueos"])


def _probar() -> None:
    """Demostración: intenta salir a cuatro servicios en la nube y a OVMS."""
    import socket
    sys.stdout.reconfigure(encoding="utf-8")
    activar()
    for host, puerto in (("generativelanguage.googleapis.com", 443), ("api.smith.langchain.com", 443), ("mcp.exa.ai", 443), ("1.1.1.1", 443), ("127.0.0.1", 8000)):
        try:
            socket.create_connection((host, puerto), 3).close()
            print(f"➡️  {host}:{puerto} conectó")
        except SalidaBloqueada:
            print(f"🔒 {host}:{puerto} bloqueado por la guardia")
        except OSError as e:
            print(f"⚠️  {host}:{puerto} no conectó, pero no por la guardia ({type(e).__name__})")


if __name__ == "__main__":
    _probar()
