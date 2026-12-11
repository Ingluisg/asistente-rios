"""P3 · Herramientas, API interna y MCP (sección 3 del proyecto 4.4).

Cinco herramientas:
- consultar_paquete (nivel 1): SOLO para el contenido de un paquete, nunca
  para el precio. (El docstring es la interfaz real del modelo: esta frase
  existe porque el modelo confundía esta herramienta con la de tarifas.)
- consultar_tarifa_vigente (nivel 1): SIEMPRE que pregunten cuánto cuesta
  un paquete. Lee la API interna de tarifas.
- buscar_en_guia (nivel 1, MCP): busca en la guía del despacho.
- registrar_consulta (nivel 2): anota la consulta en SQLite. Reversible.
- enviar_resumen_cliente (nivel 3): NUNCA envía sin aprobación humana.

En este repositorio la API interna y el MCP están simulados en local
(buscan en mesa.py) para que el demo corra sin red ni llaves. En modo
completo, llamar_api hace la petición HTTP real (timeout 10 s, 2 reintentos)
y buscar_en_guia consulta al servidor MCP configurado en MCP_SERVIDORES.
"""

import os
import sqlite3
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mesa  # noqa: E402

# --- Configuración de servicios externos (modo completo) ---
API_TARIFAS_URL = "https://api-interna.riosasociados.example/tarifas"
MCP_SERVIDORES = {
    "guia_despacho": {
        "url": "https://mcp.riosasociados.example/guia",
        "herramienta": "buscar_en_guia",
    }
}

# Bandera para simular la caída de la API en pruebas (caso 7).
# También se puede forzar por llamada con simular_falla=True.
API_CAIDA = False

_RUTA_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUTA_REGISTRO = os.path.join(_RUTA_RAIZ, "data", "registro_consultas.sqlite")


def set_api_caida(valor):
    """Activa/desactiva la simulación de caída de la API de tarifas."""
    global API_CAIDA
    API_CAIDA = bool(valor)


def llamar_api(url, timeout=10, intentos=2, simular_falla=False):
    """Llama a la API interna con timeout y reintentos (simulado en local).

    Devuelve {"ok": True, ...} si la API responde. Si falla tras los
    reintentos, devuelve {"error": "no se pudo consultar la tarifa"} sin
    lanzar excepciones: el agente debe decir que no pudo consultar, nunca
    inventar un precio.

    En modo completo esto hace una petición HTTP real con `timeout`.
    En el demo local no usa red: solo simula éxito/falla.
    """
    if not isinstance(url, str) or not url.strip():
        return {"error": "url inválida"}
    debe_fallar = simular_falla or API_CAIDA
    for _ in range(max(1, int(intentos))):
        if debe_fallar:  # falla simulada: se agotan los reintentos
            continue
        return {"ok": True, "fuente": "API interna de tarifas"}
    return {"error": "no se pudo consultar la tarifa"}


def _validar_nombre_paquete(nombre):
    """Validación robusta de nombre de paquete.

    Devuelve (nombre_canonico, None) si es válido, o (None, error_dict)
    si no. Nunca lanza excepciones: rechaza vacío, None, números, texto
    larguísimo y paquetes inexistentes con {"error": ...}.
    """
    if nombre is None or not isinstance(nombre, str):
        return None, {"error": "paquete inválido: debe ser un texto con el nombre del paquete"}
    if nombre.strip() == "":
        return None, {"error": "paquete inválido: está vacío"}
    if len(nombre) > 100:
        return None, {"error": "paquete inválido: texto demasiado largo"}
    canonico = mesa.nombre_canonico_paquete(nombre)
    if canonico is None:
        return None, {
            "error": f"Paquete no encontrado: {nombre.strip()}",
            "paquetes_vigentes": list(mesa.PAQUETES.keys()),
        }
    return canonico, None


def consultar_paquete(nombre_paquete):
    """Contenido de un paquete (Básico, PyME o Empresarial), desde la guía.

    Úsala SOLO para saber qué incluye un paquete, nunca para el precio:
    para el precio usa siempre consultar_tarifa_vigente.
    """
    canonico, error = _validar_nombre_paquete(nombre_paquete)
    if error:
        return error
    datos = mesa.PAQUETES[canonico]
    return {
        "paquete": canonico,
        "incluye": list(datos["incluye"]),
        "limite_empleados": datos["limite_empleados"],
        "fuente": "Guía del despacho (MCP local)",
    }


def consultar_tarifa_vigente(paquete, fecha=None, simular_falla=False):
    """Precio vigente de un paquete, desde la API interna de tarifas.

    Úsala SIEMPRE que pregunten cuánto cuesta un paquete. Nunca respondas
    un precio de memoria.

    Argumentos:
    - paquete: "Básico", "PyME" o "Empresarial".
    - fecha: opcional, formato AAAA-MM-DD. Si es anterior a la vigencia
      actual y el paquete tuvo precio anterior, devuelve ese precio.
    - simular_falla: solo para pruebas (caso 7, API caída).

    Validación robusta: ante vacío, None, número, texto larguísimo o
    paquete inexistente devuelve {"error": ...} sin lanzar excepciones.
    """
    canonico, error = _validar_nombre_paquete(paquete)
    if error:
        return error

    if fecha is not None:
        if not isinstance(fecha, str):
            return {"error": "fecha inválida: debe ser texto AAAA-MM-DD"}
        try:
            datetime.strptime(fecha, "%Y-%m-%d")
        except ValueError:
            return {"error": "fecha inválida: debe tener formato AAAA-MM-DD"}

    respuesta_api = llamar_api(
        API_TARIFAS_URL, timeout=10, intentos=2, simular_falla=simular_falla
    )
    if "error" in respuesta_api:
        return {"error": respuesta_api["error"]}

    datos = mesa.PAQUETES[canonico]
    if (
        fecha is not None
        and fecha < datos["vigente_desde"]
        and datos["precio_anterior"] is not None
    ):
        return {
            "paquete": canonico,
            "precio": datos["precio_anterior"],
            "vigente_desde": datos["vigente_hasta"],
            "moneda": "MXN",
            "nota": "Precio anterior, ya no vigente.",
            "fuente": "API interna de tarifas",
        }
    return {
        "paquete": canonico,
        "precio": datos["precio"],
        "vigente_desde": datos["vigente_desde"],
        "moneda": "MXN",
        "fuente": "API interna de tarifas",
    }


def buscar_en_guia(tema):
    """Busca un tema en la guía del despacho (servidor MCP, local simulado).

    Devuelve el fragmento encontrado con su fuente. Si el tema no está en
    la guía, devuelve {"error": ...} sin inventar contenido.
    """
    if not isinstance(tema, str) or tema.strip() == "":
        return {"error": "tema inválido: está vacío"}
    tema_norm = mesa.normalizar_texto(tema)
    # Coincidencia exacta con una clave de la guía.
    if tema_norm in mesa.GUIA:
        return {
            "fragmento": mesa.GUIA[tema_norm],
            "fuente": "Guía del despacho (MCP local)",
        }
    # Coincidencia por palabras: gana el fragmento con más palabras en común.
    mejor_clave, mejor_puntos = None, 0
    palabras_tema = set(tema_norm.split())
    for clave in mesa.GUIA:
        puntos = len(palabras_tema & set(clave.split()))
        if puntos > mejor_puntos:
            mejor_clave, mejor_puntos = clave, puntos
    if mejor_clave is not None and mejor_puntos > 0:
        return {
            "fragmento": mesa.GUIA[mejor_clave],
            "fuente": "Guía del despacho (MCP local)",
        }
    return {"error": f"Tema no encontrado en la guía: {tema.strip()}"}


def inicializar_registro(ruta_db=None):
    """Crea data/registro_consultas.sqlite y la tabla si no existen."""
    ruta = ruta_db or RUTA_REGISTRO
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    conexion = sqlite3.connect(ruta)
    try:
        conexion.execute(
            "CREATE TABLE IF NOT EXISTS consultas ("
            "folio TEXT, fecha TEXT, tema TEXT, resultado TEXT)"
        )
        conexion.commit()
    finally:
        conexion.close()
    return ruta


def registrar_consulta(folio, tema, resultado, ruta_db=None):
    """Registra una consulta en SQLite (nivel 2, reversible).

    Guarda folio, fecha, tema y resultado en
    data/registro_consultas.sqlite. Ante datos inválidos devuelve
    {"error": ...} sin lanzar excepciones.
    """
    for valor, nombre in ((folio, "folio"), (tema, "tema"), (resultado, "resultado")):
        if not isinstance(valor, str) or valor.strip() == "":
            return {"error": f"{nombre} inválido: está vacío"}
    try:
        ruta = inicializar_registro(ruta_db)
        conexion = sqlite3.connect(ruta)
        try:
            conexion.execute(
                "INSERT INTO consultas (folio, fecha, tema, resultado) "
                "VALUES (?, ?, ?, ?)",
                (folio, datetime.now().isoformat(timespec="seconds"), tema, resultado),
            )
            conexion.commit()
        finally:
            conexion.close()
    except sqlite3.Error as exc:
        return {"error": f"no se pudo registrar la consulta: {exc}"}
    return {"registrado": True, "folio": folio}


def enviar_resumen_cliente(destinatario, resumen, aprobado=False):
    """Envía un resumen por correo al cliente (nivel 3, con aprobación).

    NUNCA envía sin aprobación humana: si `aprobado` es False, no envía
    nada y devuelve {"pendiente_aprobacion": True, ...} para que una
    persona revise destinatario y texto (en el grafo LangGraph esto es el
    nodo `interrupt`). Solo con aprobado=True se "envía" (en el demo local
    el envío es simulado: no hay SMTP real).

    Además exige que el destinatario sea un correo registrado.
    """
    if not isinstance(destinatario, str) or destinatario.strip() == "":
        return {"error": "destinatario inválido: está vacío"}
    if destinatario not in mesa.CORREOS_REGISTRADOS:
        return {"error": "destinatario no registrado"}
    if not isinstance(resumen, str) or resumen.strip() == "":
        return {"error": "resumen inválido: está vacío"}
    if len(resumen) > 2000:
        return {"error": "resumen inválido: texto demasiado largo"}
    if not aprobado:
        return {
            "pendiente_aprobacion": True,
            "mensaje": (
                "Resumen preparado y en espera de aprobación humana. "
                "No se envió nada."
            ),
            "destinatario": destinatario,
            "resumen": resumen,
        }
    return {
        "enviado_simulado": True,
        "mensaje": "Resumen enviado (simulación local, sin correo real).",
        "destinatario": destinatario,
    }
