# Primera Capa · Agente de cotización

Un agente en LangGraph lee una solicitud, elige herramientas, revisa seguridad y tamaño, calcula el precio con la fórmula, redacta la respuesta y **se detiene hasta que el taller apruebe**. Al aprobar, la respuesta se guarda en `salidas/`; el agente nunca envía nada. Todos los casos son sintéticos.

**Requisitos:** Python 3.12 y [uv](https://docs.astral.sh/uv/), o solo Python con `pip`.

1. Instala: `uv sync` (o `pip install -r requirements.txt`).
2. Copia `.env.example` como `.env`. Pon `GEMINI_API_KEY` (gratuita, de [AI Studio](https://aistudio.google.com/apikey)) y `LANGSMITH_API_KEY` (de [LangSmith](https://smith.langchain.com)).
3. Pruebas, sin internet ni llaves: `uv run pytest`
4. Un caso: `uv run python -m agent.run --case H1`. Aprueba o rechaza con el comando que aparece al final, incluso después de cerrar la terminal.
5. Una solicitud propia: `uv run python -m agent.run --text "Se rompió el clip de la guantera de mi Tsuru 2009"`
6. Los 9 casos en LangSmith, sin y con guardrails:
   `uv run python -m agent.evaluate --guardrails off` y `uv run python -m agent.evaluate --guardrails on --repeat 3`

Si usas `pip`, escribe los comandos sin `uv run`.

| Herramienta | Qué es | Quién la usa |
|---|---|---|
| `buscar_catalogo` | Propia: piezas ya diseñadas (`core/data/catalog.csv`) | El modelo |
| `verificar_vehiculo` | Servicio externo: registro público de la NHTSA | El modelo |
| `buscar_en_linea` | Servicio externo por **MCP en línea**: Exa (`agent/tools.py`, `MCP_SERVERS`) | El modelo |
| `guardar_respuesta` | Propia: guarda la respuesta | El código, solo después de la aprobación |

Guardrails: `agent/policy.py`. Grafo: `agent/graph.py`. Evidencia: `evidence/4.4/`.
