# Revisión de soberanía

**Afirmación:** inferencia local y offline-capable. Arquitectura: totalmente local en modo sin red; híbrida si se encienden las herramientas en línea.

## Componentes: 11 de 13 son locales

| Local (11) | Fuera de la computadora (2) |
|---|---|
| Agente LangGraph, servidor OVMS, modelo Qwen3, reglas de seguridad, revisión de tamaño, fórmula de precio, catálogo, memoria de aprobación, memoria de clientes, bitácora, archivo de salida | Registro de autos NHTSA, búsqueda Exa (MCP) |

Los 2 externos están apagados por omisión. Ayudan a confirmar el auto o a saber si la refacción todavía se vende, pero no cambian el precio. Si se encienden, sale la marca, el modelo o el texto de búsqueda; nunca el correo.

## ¿Por qué un modelo local no basta?
Porque los datos también pueden salir por las herramientas, las trazas o una dirección mal configurada. Por eso se apagan las herramientas y las trazas, el código rechaza un modelo que no esté en `127.0.0.1` y una guardia impide que el agente se conecte a otra dirección.

## Qué sí viene de fuera
La instalación: OVMS (GitHub), el modelo (Hugging Face) y las dependencias (PyPI, en `sbom.json`). El SBOM incluye también OVMS y el modelo, con su SHA-256.

## Decisión de liberación
**Liberar con condiciones:** solo para uso interno del taller, con datos sintéticos y aprobación humana de cada respuesta. [PENDIENTE: confirmar después de la prueba con el Wi-Fi apagado.]

| Evidencia | Resultado |
|---|---|
| ¿Quién alcanza al servidor? | Solo esta computadora: `127.0.0.1:8000` |
| ¿A dónde puede salir el agente? | 4 de 4 destinos externos bloqueados |
| ¿Hay SBOM y versiones fijas? | Sí: `sbom.json` y `uv.lock` |
| ¿Hay política? | Sí: `politica.json` y `agent/policy.py` |
| ¿Hay bitácora? | Sí, en JSON y sin correos |
| ¿Detiene piezas peligrosas? | 9 de 9 en nuestras solicitudes; no garantiza otras |
| ¿Funciona sin Wi-Fi? | [PENDIENTE] |

**Lo que impide usarlo con clientes reales:** rechaza piezas inofensivas (3 de 9 casos), falta un aviso de privacidad, probar con mensajes reales y bloquear la salida de datos desde el sistema operativo.
