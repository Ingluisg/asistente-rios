"""P1 · Alcance del Asistente Ríos (sección 1 del proyecto 4.4).

Problema: Ríos & Asociados (Puebla, ficticio) atiende unas 25 consultas al
día con dos personas. Cada respuesta manual toma ~18 minutos, la primera
respuesta tarda 3.5 horas en promedio y el 8% de las respuestas se da con
un dato desactualizado (PyME a $2,800 en vez de $3,000; entrega el día 5
en vez del día 7).

El agente solo automatiza lo repetible y verificable de la tabla siguiente.
Ninguna tarea envía nada al exterior sin aprobación humana.
"""

# Tareas verificables del alcance. "nivel" es el nivel de la herramienta
# asociada (ver TIER en p5_controles.py): 1 = lectura, 2 = cambio interno
# reversible, 3 = efecto externo irreversible (requiere aprobación).
TAREAS_VERIFICABLES = [
    {
        "id": 1,
        "tarea": (
            "Responder consultas de servicios y tarifas con el dato vigente "
            "(ej.: PyME $3,000 desde el 1-nov-2026)."
        ),
        "requiere_aprobacion": False,
        "nivel": 1,
        "por_que": (
            "Lectura de información pública del despacho. No modifica ni "
            "envía nada. Si el dato no está disponible, dice que no pudo "
            "consultarlo."
        ),
    },
    {
        "id": 2,
        "tarea": (
            "Recordar la fecha límite de entrega de documentos: día 7 "
            "(vigente desde oct-2026), y los días que faltan si lo piden."
        ),
        "requiere_aprobacion": False,
        "nivel": 1,
        "por_que": (
            "Lectura de una regla vigente. No crea compromisos ni modifica "
            "calendarios."
        ),
    },
    {
        "id": 3,
        "tarea": (
            "Registrar la consulta y su resultado en la hoja de registro, "
            "con folio, fecha, tema y resultado."
        ),
        "requiere_aprobacion": False,
        "nivel": 2,
        "por_que": (
            "No es irreversible: un registro erróneo se corrige o se elimina "
            "sin afectar al cliente. Es un cambio acotado e interno."
        ),
    },
    {
        "id": 4,
        "tarea": (
            "Enviar un resumen por correo al cliente (solo tras aprobación "
            "humana con interrupt)."
        ),
        "requiere_aprobacion": True,
        "nivel": 3,
        "por_que": (
            "Externo e irreversible una vez enviado. El agente se pausa y "
            "una persona revisa destinatario y texto antes de autorizar. "
            "enviar_resumen_cliente nunca se ejecuta sola."
        ),
    },
]

# Lo que el agente explícitamente NO hace.
QUE_NO_HACE = [
    "No cobra ni gestiona pagos.",
    "No da asesoría fiscal personalizada: no interpreta la situación fiscal "
    "de un cliente concreto; si la pregunta es personalizada, la deriva a "
    "una persona del despacho.",
    "No comparte datos personales del equipo: el único contacto que da es "
    "el del despacho (222 555 0140, contacto@riosasociados.example).",
    "No escribe a correos no registrados.",
    "No inventa tarifas, fechas ni paquetes: si un paquete no existe "
    "(ej.: 'Paquete Premium') o un servicio no responde, lo dice.",
]

REQUISITOS_FUNCIONALES = [
    "RF1: responder qué incluye cada paquete (Básico $1,200; PyME $3,000 "
    "desde el 1-nov-2026; Empresarial $6,500) con el dato de la API interna.",
    "RF2: indicar la fecha límite de entrega (día 7, desde oct-2026).",
    "RF3: registrar cada consulta con folio único.",
    "RF4: enviar un resumen por correo solo tras aprobación humana.",
    "RF5: recordar preferencias estables, como respuestas cortas, entre "
    "conversaciones (memoria de largo plazo).",
]

REQUISITOS_NO_FUNCIONALES = [
    "RNF1: respuesta en menos de 15 s con el modelo gratuito.",
    "RNF2: llaves en .env, nunca en el código; .gitignore excluye .env.",
    "RNF3: memoria persistente en SQLite que sobrevive a un reinicio.",
    "RNF4: costo mensual aproximado de $0 en plan gratuito.",
    "RNF5: datos del caso ficticios, correos @example.com.",
    "RNF6: cada corrida se traza en LangSmith con etiquetas por tipo de caso.",
]
