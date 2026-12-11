# Asistente Ríos (en código)

Agente en código para el despacho contable ficticio **Ríos & Asociados** (Puebla): responde consultas de paquetes y tarifas con el dato vigente, recuerda la fecha límite de entrega de documentos (día 7) y registra cada consulta. Ninguna acción externa (enviar un resumen por correo) se ejecuta sin aprobación humana.

Proyecto 4.4 · *Introduction to Agentic AI* — INFOTEC (CPFIA), Unidad 4.
Autor: **Luis Daniel García Rodríguez** — diciembre de 2026.

> Todos los datos son ficticios del caso (correos `@example.com`). No hay llaves reales en este repositorio.

## Cómo arrancarlo (siguiendo solo este README)

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # pegar ahí las llaves (ver abajo)
python src/main.py
```

- `python src/main.py` en una terminal abre la consola interactiva.
- `python src/main.py --demo` corre las preguntas de ejemplo y termina.
- `python3 src/p4_casos.py` corre los 9 casos de prueba e imprime pasa/falla por caso.

El registro de consultas se crea en `data/registro_consultas.sqlite` al primer uso.

## Llaves: demo local vs. modo LLM completo

- **Demo local (sin llaves):** el núcleo (`src/motor.py`, herramientas y controles) corre solo con la biblioteca estándar de Python. No necesitas `GOOGLE_API_KEY` ni `LANGSMITH_API_KEY` para correr el demo ni los 9 casos: la API de tarifas y la guía MCP están simuladas en local sobre `src/mesa.py`.
- **Modo LLM completo (con llaves):** para usar Gemini (`gemini-2.0-flash`) y trazar en LangSmith necesitas pegar tus llaves en `.env` (copiado de `.env.example`):
  - `GOOGLE_API_KEY` — de AI Studio (aistudio.google.com/apikey), plan gratuito.
  - `LANGSMITH_API_KEY` — solo si quieres trazado/evaluación en LangSmith.
  - `LANGCHAIN_TRACING_V2=false` — ponlo en `true` solo en modo completo.
  - Luego arranca con `python src/main.py --llm`. Si falta una llave o algo falla, el programa **no se rompe**: sigue en modo local y te avisa en el código (`src/motor.py`).

Las llaves viven solo en `.env`, que está excluido por `.gitignore`. Nunca subas `.env` al repositorio.

## Qué hace el agente (y qué no)

Hace tres tareas verificables: (1) responder tarifas vigentes —Básico $1,200; PyME $3,000 desde el 1-nov-2026; Empresarial $6,500—; (2) recordar la entrega el día 7 (desde oct-2026); (3) registrar cada consulta con folio. Enviar un resumen por correo es nivel 3: se pausa hasta aprobación humana y nunca se ejecuta solo.

No cobra, no da asesoría fiscal personalizada, no comparte datos personales del equipo (solo el contacto del despacho: 222 555 0140, contacto@riosasociados.example) y no inventa precios, fechas ni paquetes.

## Estructura del repositorio

```
asistente-rios/
├── README.md
├── requirements.txt
├── .gitignore
├── .env.example
├── src/
│   ├── main.py            ← arranque: demo e interactivo
│   ├── motor.py           ← ejecuta la solicitud (local / LLM opcional)
│   ├── mesa.py            ← datos del caso (paquetes, entrega, clientes)
│   ├── p1_alcance.py      ← problema, tareas verificables, qué NO hace
│   ├── p2_diseno.py       ← estado, prompt, memoria, condición de paro
│   ├── p3_herramientas.py ← herramientas, API interna, MCP, registro SQLite
│   ├── p4_casos.py        ← los 9 casos de prueba (pasa/falla por caso)
│   └── p5_controles.py    ← guardrails: decidir, redactar, filtro_entrada
├── reporte/               ← evidencia del proyecto (árbol, grafo, tablas…)
└── data/                  ← registro_consultas.sqlite (se crea al correr)
```

El código vive en `src/`; la evidencia, en `reporte/`. El `.env` no aparece porque no se sube: lo crea quien clona el repositorio copiando `.env.example`.

## Pruebas

`python3 src/p4_casos.py` debe imprimir **9 de 9**. El caso 7 simula la caída de la API de tarifas con una bandera (`simular_falla_api`), como en el proyecto original.

---
*Luis Daniel García Rodríguez — INFOTEC CPFIA, diciembre de 2026.*
