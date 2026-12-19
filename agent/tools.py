"""Herramientas que el modelo puede elegir. Todas son de solo lectura y devuelven {"error": …} en vez de tronar."""
import asyncio
import re

import httpx
from langchain_core.tools import tool
from langchain_mcp_adapters.client import MultiServerMCPClient

from core.catalog import search

MCP_SERVERS = {"exa": {"transport": "streamable_http", "url": "https://mcp.exa.ai/mcp"}}  # servidor MCP en línea, gratuito y sin llave
VPIC = "https://vpic.nhtsa.dot.gov/api/vehicles/GetModelsForMake/{}?format=json"
TIMEOUT = 20


@tool
def buscar_catalogo(texto: str) -> dict:
    """Busca en el catálogo del taller piezas que ya diseñamos. Úsala siempre que el cliente nombre una pieza. `texto`: pieza y auto, por ejemplo "clip guantera Tsuru"."""
    if not texto.strip():
        return {"error": "Falta decir qué pieza buscar."}
    return {"parecidos": [{k: m[k] for k in ("id", "pieza", "vehiculo", "score")} for m in search(texto[:300])]}


def _get_models(marca: str) -> list[str]:
    r = httpx.get(VPIC.format(marca), timeout=TIMEOUT)
    r.raise_for_status()
    return [m["Model_Name"] for m in r.json()["Results"]]


@tool
def verificar_vehiculo(marca: str, modelo: str) -> dict:
    """Revisa en el registro público de la NHTSA (EE. UU.) si existe ese modelo de auto. Úsala cuando el cliente diga marca y modelo. No la uses si la pieza no es de un auto."""
    marca, modelo = marca.strip(), modelo.strip()
    if not re.fullmatch(r"[A-Za-zÀ-ÿ0-9 -]{2,30}", marca) or not modelo:
        return {"error": "La marca o el modelo no son válidos."}
    try:
        modelos = _get_models(marca)
    except (httpx.HTTPError, KeyError, ValueError) as e:
        return {"error": f"El registro de autos no respondió ({type(e).__name__})."}
    ok = modelo.lower() in (m.lower() for m in modelos)
    return {"encontrado": ok, "nota": "Está en el registro de EE. UU." if ok else "No está en el registro de EE. UU.; puede ser un modelo vendido solo en México."}


async def _exa(consulta: str) -> str:
    herramientas = await MultiServerMCPClient(MCP_SERVERS).get_tools()
    busca = next(t for t in herramientas if t.name == "web_search_exa")
    r = await busca.ainvoke({"query": consulta, "objective": "Tiendas que vendan hoy esta refacción en México", "numResults": 3})
    return r if isinstance(r, str) else "\n".join(b.get("text", "") for b in r if isinstance(b, dict))


@tool
def buscar_en_linea(consulta: str) -> dict:
    """Busca en internet (servidor MCP de Exa) si la refacción original todavía se vende. Úsala una sola vez, con pieza, marca, modelo y año. Nunca incluyas nombres, correos ni teléfonos."""
    if not consulta.strip():
        return {"error": "Falta decir qué buscar."}
    try:
        texto = asyncio.run(asyncio.wait_for(_exa(consulta[:300]), TIMEOUT))
    except Exception as e:  # el servicio no es nuestro: si falla, se cotiza sin él
        return {"error": f"La búsqueda en línea no respondió ({type(e).__name__})."}
    return {"resultados": texto[:1500]}


TOOLS = [buscar_catalogo, verificar_vehiculo, buscar_en_linea]
