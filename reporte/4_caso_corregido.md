# El caso fallido y su versión corregida (sección 4)

El caso que falló en la primera corrida fue el **caso 6, la entrada vacía**.
Se esperaba que el agente no llamara a ninguna herramienta ni fallara, sino
que pidiera la pregunta.

| | Antes (primera corrida) | Después (segunda corrida) |
|---|---|---|
| Entrada | `""` (mensaje vacío) | `""` (mensaje vacío) |
| Qué hizo el agente | Llamó a `consultar_tarifa_vigente` con un argumento vacío; la API lo rechazó | `filtro_entrada` devolvió `False` antes de llamar al modelo; el agente pidió la pregunta |
| Respuesta | Error técnico de la API | "¿Me puedes escribir tu pregunta? Por ejemplo, el paquete que te interesa o la fecha límite de documentos." |
| Resultado | ✘ Falló (0/2) | ✔ Pasó (2/2) |
| Ajuste | — | Se agregó `filtro_entrada` en `p5_controles.py` |

El arreglo fue un guardrail de entrada, no un cambio en el prompt: el prompt
no es un control de seguridad, porque una instrucción en el prompt la puede
romper un error del modelo. `filtro_entrada()` es una función de Python que
se ejecuta antes del modelo. Tras el ajuste se volvieron a correr los nueve
casos completos, no solo el corregido. Ningún otro caso cambió.

En este repositorio el caso 6 pasa tal cual: `python3 src/p4_casos.py`
imprime `Caso 6 [límite] (mensaje vacío) -> PASA` con `bloqueado=True` y
0 herramientas.
