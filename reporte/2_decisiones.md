# Decisiones de diseño (sección 2)

| Decisión | Elegida | Alternativa descartada | Razón |
|---|---|---|---|
| Framework | LangGraph (grafo e `interrupt`) | LangChain simple, sin grafo | La aprobación humana con `interrupt` y la recuperación tras reinicio exigen grafo y checkpointer; LangChain simple oculta el bucle y no deja insertar la política. |
| Memoria | SQLite persistente + store | Solo RAM | La RAM se pierde al reiniciar, con la aprobación pendiente; SQLite sobrevive y el store recuerda preferencias entre hilos. |
| Modelo | Gemini gemini-2.0-flash, gratuito | Modelo de pago o local | Cubre ~25 consultas/día con costo ~$0 y latencia menor a 15 s. |
| Reintentos | API: 10 s y 2 reintentos; máx. 6 pasos | Reintentar sin límite | Sin límite se cuelga la solicitud y se agota la cuota; con 2 reintentos el agente falla de forma controlada y dice que no pudo consultar. |

## Análisis crítico

¿Se justifica LangGraph? Sí, pero por un solo requisito: si el agente solo
respondiera tarifas, LangChain simple habría bastado y habría menos código.
LangGraph se justifica por la aprobación humana con `interrupt` y la
recuperación tras reinicio. El costo es real: más código y un grafo que
explicar.

¿Qué pasa con la memoria si el proceso se reinicia? Con `PERSISTENTE = True`,
el checkpointer SQLite sobrevive: el archivo sigue en disco, el hilo se
recupera por `thread_id` y la conversación continúa, incluida una aprobación
pendiente. Lo que se pierde es la RAM no guardada y una vuelta en curso aún
no persistida; por eso el grafo persiste tras cada paso.
