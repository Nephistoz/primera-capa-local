# Primera Capa · Agente local de cotización (proyecto 5.4)

Un agente en LangGraph lee la solicitud de un cliente, consulta el catálogo, revisa seguridad y tamaño, calcula el precio con una fórmula, redacta la respuesta y **se detiene hasta que el taller apruebe**. El modelo corre en esta computadora con OpenVINO Model Server (OVMS).

**Afirmación de localidad:** *inferencia local y offline-capable*. Una vez instalado, cotiza sin red. No decimos "100 % privado": la instalación, el sistema operativo y el catálogo de dependencias sí vienen de fuera. Todos los datos de ejemplo son sintéticos.

## Instalar y arrancar (Windows 11)

Requisitos: Python 3.12, [uv](https://docs.astral.sh/uv/), 8 GB de RAM libres recomendados y [Visual C++ x64](https://aka.ms/vs/17/release/VC_redist.x64.exe).

1. **Agente**

   ```powershell
   git clone https://github.com/Nephistoz/primera-capa-local
   cd primera-capa-local
   uv sync
   copy .env.example .env
   ```

2. **Servidor OVMS 2026.5.1** (148 MB, una sola vez)

   ```powershell
   mkdir C:\IA -Force; cd C:\IA
   curl.exe -fLO https://github.com/openvinotoolkit/model_server/releases/download/v2026.5.1/ovms_windows.zip
   tar -xf ovms_windows.zip
   .\ovms\ovms.exe --version
   ```

3. **Modelo.** En una terminal aparte, dentro de `primera-capa-local`. La primera vez descarga [OpenVINO/Qwen3-1.7B-int4-ov](https://huggingface.co/OpenVINO/Qwen3-1.7B-int4-ov) (1.21 GB); déjala abierta.

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\modelo.ps1
   ```

4. **Cotizar un caso y aprobarlo.** El comando de aprobación aparece al final.

   ```powershell
   uv run python -m agent.run --case H1
   ```

Otros comandos: una solicitud propia, `uv run python -m agent.run --text "Se rompió el clip de la guantera de mi Tsuru 2009"`; pruebas sin modelo ni red, `uv run pytest`; los 9 casos con el modelo, `uv run python -m agent.evaluate`.

## Qué decide cada parte

| Parte | Quién decide |
|---|---|
| Entender el mensaje y redactar | Modelo local |
| Seguridad, tamaño y precio | Código (`core/`) |
| Aprobar o rechazar | Una persona |

Herramientas: `buscar_catalogo` es local. `verificar_vehiculo` (NHTSA) y `buscar_en_linea` (Exa) salen de la computadora y están **apagadas** por omisión.

## Resultados y límites

- H1 cotiza $220. De los 9 casos, 6 salen bien, igual en 3 repeticiones; H3, E1 y E3 se rechazan aunque son inofensivos.
- Mediana de 10.8 s por solicitud en un Intel Core i7-13620H.
- Deja unos 5 GB de RAM libres: OVMS llegó a usar 3.5 GB. Si el modelo no responde, el agente avisa, no da precio y termina con error.

## Documentos

- [HARDWARE_PLAN.md](HARDWARE_PLAN.md): equipo, modelo, precisión, runtime y memoria.
- [PRUEBAS.md](PRUEBAS.md): pruebas de las 4 categorías y caso fallido.
- [RIESGOS.md](RIESGOS.md) y [SOVEREIGNTY.md](SOVEREIGNTY.md): riesgos, mitigación y decisión de liberación.
- `politica.json`: ajustes permitidos. `agent/policy.py`: reglas bloqueadas. `agent/red.py`: guardia de red (pruébala con `uv run python -m agent.red`).
- `sbom.json`: inventario de componentes (CycloneDX), con OVMS y el modelo. Se regenera con `uv run python scripts/sbom.py`.
- Paquete: `scripts\paquete.ps1` crea el zip y su SHA-256; `scripts\verificar_paquete.ps1` lo revisa.
- `evidence/5.4/`: resultados y bitácora.
