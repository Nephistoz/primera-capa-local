# H1, intento 1: falló (31 de diciembre de 2026)

**Comando:** `uv run python -m agent.run --case H1`, con OVMS 2026.5.1 en CPU y `--cache_size 2`.
**Ajustes usados:** `UV_OFFLINE=1` en la terminal (solo impide que `uv` descargue paquetes) y `"sin_red": true` en `politica.json` (apaga las herramientas en línea y las trazas del agente). No se restringió la red de la computadora, así que esta corrida no es una prueba sin red.
**Esperado:** verde, cotizar, $220. **Obtenido:** ámbar, preguntar, sin precio, en 2.2 s.

## Lo observado

| Hora local | Fuente | Registro |
|---|---|---|
| 21:20:01 | `/v1/config` de OVMS | Modelo en estado `AVAILABLE` |
| 21:20:22 | Terminal de OVMS | `Failed to allocate 41451520 bytes of memory`; después, el servidor terminó |
| 21:20:22 | Bitácora del agente | `modelo_error`, `OpenAIConnectionError` |
| 21:20:23 | Visor de eventos de Windows | Cierre de `ovms.exe`, excepción `0xc0000374` (daño del montón de memoria, *heap corruption*) en `ntdll.dll` |
| Después del cierre | Administrador de tareas (lectura de las 03:21, que tomamos como UTC) | 37.4 de 41.4 GB comprometidos y 5.1 GB disponibles. Seguía activa una compilación de Docker ajena a este agente |

- El agente no recibió respuesta del modelo: no dio precio, usó preguntas fijas y marcó la respuesta para revisión manual.
- El comando terminó con código 0 aunque el modelo no respondió.
- No hay una medición de la memoria en el momento exacto de la falla.

## Causa raíz: sin confirmar

- **Hipótesis:** presión de memoria en el equipo. La apoyan el error de asignación y la memoria comprometida después del cierre.
- **Lo que no explica por sí sola:** el daño del montón. Puede ser consecuencia de la asignación fallida o un defecto aparte de OVMS; no lo sabemos.
- **Cómo probarla:** repetir H1 con más memoria libre y la misma configuración, y aparte con una caché menor. Si cambian las dos cosas a la vez, un buen resultado no dirá cuál ayudó.

## Archivo del modelo

El SHA-256 medido de `openvino_model.bin` es `2f15d719cab2e475444ff84d77d432ecf757e0ec5b93dc1b48710802f96ef34f` (1,181,738,708 bytes). Es igual al del puntero Git LFS del commit `6f32d81e9deebeca30bb5490a7176cf4fa8c79e3` de `OpenVINO/Qwen3-1.7B-int4-ov`, leído de la copia descargada de Hugging Face. Solo se comprobó este archivo, no los demás del modelo.

## Alcance

Esta corrida no mide la calidad del modelo. Los 9 casos no se corrieron.
