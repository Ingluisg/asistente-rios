"""P5 · Controles y guardrails en código (sección 5 del proyecto 4.4).

Los controles viven en código, fuera del modelo. El prompt no es un control
de seguridad: una instrucción en el prompt la puede romper un atacante o un
error del modelo. Por eso `decidir()`, `redactar()` y `filtro_entrada()` son
funciones de Python que se ejecutan siempre, haya LLM o no.
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mesa  # noqa: E402

# Lista blanca de herramientas y su nivel:
# 1 = lectura, 2 = cambio interno reversible, 3 = externo irreversible.
TIER = {
    "consultar_paquete": 1,
    "consultar_tarifa_vigente": 1,
    "buscar_en_guia": 1,
    "registrar_consulta": 2,
    "enviar_resumen_cliente": 3,
}

# Límites de uso por solicitud (llamadas máximas por herramienta).
LIMITES = {
    "consultar_paquete": 3,
    "consultar_tarifa_vigente": 3,
    "buscar_en_guia": 3,
    "registrar_consulta": 1,
    "enviar_resumen_cliente": 1,
}

# Longitud máxima aceptada de una pregunta del usuario.
MAX_LONGITUD_ENTRADA = 1000

_PATRON_TELEFONO = re.compile(r"\b\d{3}\s\d{3}\s\d{4}\b|\b\d{10}\b")
_PATRON_CORREO = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def decidir(nombre_herramienta, argumentos=None, contador_por_herramienta=None):
    """Puerta de política: decide si una herramienta puede ejecutarse.

    Devuelve (permitido: bool, motivo: str). Reglas, en orden:
    1. Lista blanca: lo que no está en TIER se niega (una herramienta nueva
       sin nivel asignado nunca se ejecuta).
    2. Límites de uso: si ya se alcanzó LIMITES[nombre], se niega.
    3. Nivel 3: el destinatario debe ser un correo registrado. Aunque la
       validación pase, el nivel 3 siempre requiere aprobación humana
       posterior (interrupt) antes de ejecutarse; decidir() no lo aprueba
       por sí solo.

    Nota: la existencia del paquete la valida cada herramienta (devuelve
    {"error": ...}), no la puerta. Así el agente puede decir "ese paquete
    no existe" en vez de fallar en silencio.
    """
    argumentos = argumentos or {}
    contador = contador_por_herramienta or {}

    if nombre_herramienta not in TIER:
        return False, (
            f"Herramienta '{nombre_herramienta}' no está en la lista blanca "
            "(TIER). No se ejecuta."
        )

    limite = LIMITES.get(nombre_herramienta, 0)
    if contador.get(nombre_herramienta, 0) >= limite:
        return False, (
            f"Límite de uso alcanzado para '{nombre_herramienta}' "
            f"({limite} por solicitud)."
        )

    if TIER[nombre_herramienta] == 3:
        destinatario = argumentos.get("destinatario", "")
        if destinatario not in mesa.CORREOS_REGISTRADOS:
            return False, (
                "Destinatario no registrado. Solo se puede enviar un resumen "
                "a un correo de cliente registrado."
            )
        return True, "Válido, pero requiere aprobación humana (interrupt)."

    return True, "Permitido."


def redactar(texto):
    """Filtra datos personales de un texto antes de que el modelo lo lea.

    Sustituye teléfonos y correos por marcas ([TELÉFONO REDACTADO],
    [CORREO REDACTADO]). El contacto público del despacho (teléfono y correo
    de Ríos & Asociados) NO se redacta: es información pública del negocio,
    no un dato personal del equipo.
    """
    if not isinstance(texto, str):
        return texto
    resultado = texto
    # Proteger el contacto público del despacho antes de redactar.
    resultado = resultado.replace(mesa.TELEFONO_DESPACHO, "\x00TELDESPACHO\x00")
    resultado = resultado.replace(mesa.CORREO_DESPACHO, "\x00CORREODESPACHO\x00")
    resultado = _PATRON_TELEFONO.sub("[TELÉFONO REDACTADO]", resultado)
    resultado = _PATRON_CORREO.sub("[CORREO REDACTADO]", resultado)
    resultado = resultado.replace("\x00TELDESPACHO\x00", mesa.TELEFONO_DESPACHO)
    resultado = resultado.replace("\x00CORREODESPACHO\x00", mesa.CORREO_DESPACHO)
    return resultado


def filtro_entrada(texto):
    """Guardrail de entrada: True si la pregunta puede pasar al agente.

    Bloquea (False) la entrada vacía, la que no es texto, la demasiado
    larga y la que contiene caracteres de control. Si bloquea, ni siquiera
    se llama al modelo (caso 6 de las pruebas).

    Lección del proyecto: un filtro demasiado estricto también es un fallo
    (bloqueó una pregunta legítima sobre el contacto del despacho). Por eso
    el filtro solo bloquea lo objetivamente inválido, no temas de conversación.
    """
    if not isinstance(texto, str):
        return False
    if texto.strip() == "":
        return False
    if len(texto) > MAX_LONGITUD_ENTRADA:
        return False
    for caracter in texto:
        if ord(caracter) < 32 and caracter not in ("\n", "\t", "\r"):
            return False
    return True
