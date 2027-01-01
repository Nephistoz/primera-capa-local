# Plan de hardware

## Equipo
Intel Core i7-13620H (sin NPU), 31.6 GB de RAM, Intel UHD Graphics y NVIDIA RTX 4060 Laptop. Perfil: `evidence/5.4/capturas/perfil.png` [PENDIENTE].

## Sistema actual y propuesto

```mermaid
flowchart LR
  subgraph Actual["Antes (4.4)"]
    C1[Cliente] --> A1[Agente] --> G[Gemini en la nube] --> A1 --> H1{{Aprobación}}
  end
  subgraph Propuesto["Ahora (5.4): todo en 127.0.0.1"]
    C2[Solicitud] --> R[Revisión de palabras<br/>de seguridad] -->|sin riesgo| I[Interpretar<br/>Qwen3 INT4 en OVMS]
    R -->|freno, motor...| X[Rechazo preparado<br/>sin usar el modelo]
    I --> K[(Catálogo local)] --> P[Seguridad, tamaño y precio<br/>código] --> D[Redactar<br/>Qwen3 INT4] --> H2{{Aprobación del taller}}
    X --> H2 --> S[salidas/]
  end
```

**Una solicitud (H1).** "Se rompió el clip de la tapa de la guantera de mi Nissan Tsuru 2009" → no tiene palabras de seguridad → el modelo consulta el catálogo y extrae pieza, auto y cantidad → el código la marca verde y calcula $220 → el modelo redacta, el código agrega el precio → el taller aprueba.

## Decisiones

| Decisión | Elegido | Alternativa descartada | Por qué |
|---|---|---|---|
| Modelo | [Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | Qwen3-4B | El más chico que debe completar la tarea: entiende español y llama herramientas. El precio y la seguridad no dependen de él |
| Precisión | INT4 (NNCF, `INT4_ASYM`, ratio 0.8, grupo 128) | INT8 (1.75 GB) | Menos memoria. No medimos INT8 ni el original, así que no sabemos cuánta calidad costó comprimir |
| Runtime | OVMS (servido) | OpenVINO GenAI incrustado | El agente ya habla la API compatible con OpenAI; un modelo cargado sirve a varios programas |
| Dispositivo | CPU Intel | RTX 4060 | OpenVINO está optimizado para Intel y el agente podrá correr en equipos sin tarjeta dedicada |

## Conversión y tamaño

| Versión | Tamaño |
|---|---|
| Qwen3-1.7B original | 4.06 GB |
| Qwen3-1.7B INT4 OpenVINO | 1.21 GB (70 % menos) |

Usamos la versión que Intel ya publicó convertida. El comando equivalente, no ejecutado por nosotros, es:

```powershell
optimum-cli export openvino --model Qwen/Qwen3-1.7B --weight-format int4 --ratio 0.8 --group-size 128 Qwen3-1.7B-int4-ov
```

## Memoria estimada

| Parte | GB |
|---|---|
| Pesos INT4 | 1.2 |
| Memoria de la conversación (KV), límite fijado | 1.0 |
| Servidor y agente | 1.0 |
| **Total** | **3.2** |

Una solicitud de 4,000 tokens usa unos 0.46 GB de KV en FP16 (28 capas × 8 cabezas × 128 × 2 × 2 bytes por token), y menos en el formato compacto (`u8`) que usamos, así que 1 GB alcanza.

**Medido:** la memoria privada de OVMS pasó de 382 MB al arrancar a 2,564 MB con la primera respuesta, y llegó a 3,500 MB después de todas las pruebas. La memoria se toma al usar el modelo, no al cargarlo.

**Una falla real:** con 2 GB de KV, OVMS terminó en la primera solicitud con un error de asignación de memoria. La presión de memoria es la hipótesis, no una causa confirmada (`evidence/5.4/h1-intento-1.md`).

Con menos de 5 GB libres, la opción es la versión en la nube del proyecto 4.4 (Gemini), con aviso: ahí el texto del cliente sí sale de la computadora.

## Limitación: latencia
Mediana de 10.8 s hasta la pausa de aprobación, entre 5.5 y 25.8 s (24 corridas con el modelo; la primera de H1 tardó 26.9 s). En el 4.4, con Gemini, la mediana fue de 18 s, pero incluía la espera de nuestro límite de llamadas, así que no es una comparación directa de velocidad.

## Hipótesis
"Si paso de Gemini a un modelo local de 1.7B, el precio y la seguridad no cambian porque los decide el código, pero la extracción de datos fallará más."

**Resultado: se cumplió solo en parte.**
- El precio siempre salió de la fórmula, y la extracción sí falló: el modelo cambió la pieza del cliente por una del catálogo.
- La seguridad **sí** cambió. El modelo marcó rojas 3 piezas inofensivas de los 9 casos y verdes 2 peligrosas. Por eso agregamos reglas en código ([RIESGOS.md](RIESGOS.md)).
