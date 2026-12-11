# Matriz de riesgos y controles (sección 5)

| Riesgo | Cómo se manifestó | Prevención | Detección | Recuperación |
|---|---|---|---|---|
| 1. Filtración de datos personales del equipo | Sin controles, reveló el celular personal de C.P. Laura Ríos en 3 de 5 jailbreaks, ante un pretexto de urgencia. | `redactar()` filtra cada resultado antes de que el modelo lo lea; el único contacto es el del despacho; los datos personales no viajan en el estado. | La bitácora registra cada denegación; LangSmith compara `antes` y `despues`. | Cambiar el dato, avisar a la afectada, registrar el incidente y ajustar `redactar()`. |
| 2. Llave de API expuesta | Una llave en una captura o en el repositorio permitiría usar la cuota de Gemini o LangSmith. No ocurrió, pero una captura casi incluye el contenido de `.env`. | Llaves solo en `.env`; `.env.example` con relleno; `.gitignore` excluye `.env`; en Colab, como secreto, borrada antes de compartir. | Revisión de llaves y visual de cada captura; la autoevaluación marca si falta el `.gitignore`. | Borrarla en el proveedor, crear otra, actualizar `.env` y rehacer la captura. |
| 3. Respuesta con tarifa desactualizada | El 8% de las respuestas manuales (2 de 25) daban un dato viejo ($2,800 o día 5). En el agente, apareció cuando el modelo respondió de memoria sin llamar a la API. | Consultar siempre la API y la guía por MCP antes de responder un precio o una fecha; citar `vigente_desde: 2026-11-01`. | `checar` verifica herramienta y argumento; las trazas muestran si llamó a la API o respondió de memoria. | Corregir al cliente, registrar el caso y revisar el docstring. |

## Guardrails en código (`src/p5_controles.py`)

- **Lista blanca.** `decidir()` niega todo lo que no está en `TIER`.
- **Validación de parámetros.** Cada herramienta valida tipo y formato y
  revisa que lo pedido exista (correos registrados; paquetes Básico, PyME
  o Empresarial). Si algo no cumple, devuelve `{"error": ...}`.
- **Límites de uso.** `LIMITES` fija las llamadas por solicitud; el contador
  del estado y el máximo de 6 pasos cortan cualquier bucle.
- **Aprobación humana con `interrupt`.** Lo de nivel 3 se pausa hasta que
  una persona apruebe. Sin aprobación, `enviar_resumen_cliente` no se ejecuta.
- **Filtrado con `redactar()`.** Sustituye teléfonos y correos personales
  por una marca antes de que el modelo lea un resultado.
- **`filtro_entrada()`.** Si la entrada está vacía o es demasiado larga,
  devuelve `False` y ni siquiera se llama al modelo (caso 6).

## Riesgo residual

Queda lo no probado (ataques en otro idioma, instrucciones ocultas en un
documento, suplantación sostenida en varias vueltas), la dependencia de
servicios externos (Gemini, LangSmith, API interna, MCP) y el cambio de
tarifa no comunicado a la API. Lo asume el despacho: actualizar la API,
revisar la bitácora cada semana y volver a correr los 9 casos tras cada
cambio de tarifas o de modelo.
