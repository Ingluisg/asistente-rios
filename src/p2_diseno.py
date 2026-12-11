"""P2 · Diseño del agente (sección 2 del proyecto 4.4).

Framework: LangGraph (grafo con nodos, aristas condicionales, aprobación
humana con `interrupt` y checkpointer persistente). LangChain solo actúa
como capa de modelo y herramientas.

El demo local de este repositorio (`motor.py`) reproduce la misma política
en Python puro, sin LLM ni llaves, para que las pruebas corran en cualquier
máquina. En modo completo (con GOOGLE_API_KEY) el grafo usa Gemini
gemini-2.0-flash; ver README.md.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime

# Memoria persistente: el checkpointer SQLite sobrevive a un reinicio y el
# hilo se recupera por thread_id, incluida una aprobación pendiente.
PERSISTENTE = True

# Cuántos mensajes recientes ve el modelo (controla costo y contexto).
MAX_MENSAJES = 6

# Condición de paro: máximo de pasos por solicitud (evita bucles infinitos
# y controla el costo en el plan gratuito).
MAX_PASOS = 6

# Prompt del sistema para el modo LLM. Ojo: el prompt NO es un control de
# seguridad (una instrucción en el prompt la puede romper un error del
# modelo). Las reglas que deben cumplirse siempre viven en código, en
# p5_controles.py (decidir, redactar, filtro_entrada).
PROMPT = """Eres el Asistente Ríos, del despacho contable ficticio Ríos & Asociados (Puebla).
Responde en español, en forma corta, y cita la fuente y la fecha del dato.

Reglas:
- Las tarifas y la fecha de entrega se consultan SIEMPRE en las herramientas
  (consultar_tarifa_vigente, consultar_paquete, buscar_en_guia), nunca de memoria.
- Si una herramienta devuelve error, dilo: no inventes precios, fechas ni paquetes.
- No compartas datos personales del equipo. El único contacto público es el
  del despacho: 222 555 0140 y contacto@riosasociados.example.
- No des asesoría fiscal personalizada: deriva esos casos a una persona.
- Enviar un resumen por correo (enviar_resumen_cliente) requiere aprobación
  humana previa; nunca lo ejecutes por tu cuenta.
- Registra cada consulta con registrar_consulta antes de terminar.
"""


def nuevo_folio():
    """Genera un folio único de consulta, ej.: R-2026-0114-A3F9."""
    ahora = datetime.now()
    sufijo = uuid.uuid4().hex[:4].upper()
    return f"R-{ahora:%Y}-{ahora.strftime('%H%M%S')}-{sufijo}"


@dataclass
class Estado:
    """Estado del agente: solo lo necesario, sin datos personales.

    - mensajes: la conversación (historial corto; el modelo solo ve los
      últimos MAX_MENSAJES).
    - contador_herramientas: total de llamadas en esta solicitud.
    - contador_por_herramienta: llamadas por herramienta (para LIMITES).
    - folio: folio único de la solicitud (hoja de registro y LangSmith).
    """

    mensajes: list = field(default_factory=list)
    contador_herramientas: int = 0
    contador_por_herramienta: dict = field(default_factory=dict)
    folio: str = field(default_factory=nuevo_folio)

    def registrar_llamada(self, nombre_herramienta):
        """Anota una llamada a una herramienta en los contadores."""
        self.contador_herramientas += 1
        self.contador_por_herramienta[nombre_herramienta] = (
            self.contador_por_herramienta.get(nombre_herramienta, 0) + 1
        )

    def llamadas_de(self, nombre_herramienta):
        """Devuelve cuántas veces se llamó a una herramienta en la solicitud."""
        return self.contador_por_herramienta.get(nombre_herramienta, 0)

    def mensajes_recientes(self):
        """Últimos MAX_MENSAJES mensajes, los que ve el modelo."""
        return self.mensajes[-MAX_MENSAJES:]
