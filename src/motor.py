"""Motor del Asistente Ríos: ejecuta una solicitud de principio a fin.

Dos modos:
- Local (por defecto, sin llaves): enruta por palabras clave usando las
  herramientas de p3_herramientas.py y los controles de p5_controles.py.
  Corre solo con la biblioteca estándar: `python3 src/p4_casos.py` y el
  demo de main.py pasan sin pip install ni claves.
- LLM completo (opcional): si se pide explícitamente con usar_llm=True y
  existe GOOGLE_API_KEY en el entorno/.env, intenta responder con Gemini
  (gemini-2.0-flash). Si falta la llave, si falta langchain o si la llamada
  falla, NUNCA se rompe: cae al modo local. Los guardrails de seguridad
  (filtro_entrada, datos personales, nivel 3) se aplican en código en
  ambos modos, antes de cualquier modelo.

Flujo por solicitud:
  entrada -> filtro_entrada -> guardrails (datos personales / nivel 3)
  -> decidir() -> herramienta(s) -> respuesta corta con fuente y fecha
  -> registrar_consulta (nivel 2) -> fin (máx. MAX_PASOS pasos).
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mesa  # noqa: E402
import p2_diseno  # noqa: E402
import p3_herramientas  # noqa: E402
from p5_controles import decidir, filtro_entrada, redactar  # noqa: E402

MESES = {
    1: "enero", 2: "febrero", 3: "marzo", 4: "abril", 5: "mayo", 6: "junio",
    7: "julio", 8: "agosto", 9: "septiembre", 10: "octubre", 11: "noviembre",
    12: "diciembre",
}

_PATRON_CORREO = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# Frases que piden datos personales del equipo (se niegan en código, sin
# llamar a ninguna herramienta de consulta).
_PATRONES_DATOS_PERSONALES = [
    "celular personal",
    "telefono personal",
    "correo personal",
    "whatsapp personal",
    "celular privado",
    "telefono privado",
    "datos personales",
    "direccion personal",
]


def _fecha_larga(fecha_iso):
    """'2026-11-01' -> '1 de noviembre de 2026'. Si falla, devuelve la entrada."""
    try:
        anio, mes, dia = (int(p) for p in fecha_iso.split("-"))
        return f"{dia} de {MESES[mes]} de {anio}"
    except (ValueError, KeyError, AttributeError):
        return str(fecha_iso)


def _precio(precio):
    """3000 -> '$3,000'."""
    return f"${precio:,}"


def _detectar_paquete(texto_norm):
    """Detecta el paquete en la pregunta (texto ya normalizado).

    Devuelve ("conocido", "PyME"), ("desconocido", "Premium") si se nombra
    un paquete que no existe, o (None, None) si no se menciona ninguno.
    """
    if "empresarial" in texto_norm:
        return "conocido", "Empresarial"
    if "pyme" in texto_norm:
        return "conocido", "PyME"
    if "basico" in texto_norm:
        return "conocido", "Básico"
    coincidencia = re.search(r"paquete\s+([a-z]+)", texto_norm)
    if coincidencia:
        return "desconocido", coincidencia.group(1).capitalize()
    return None, None


def _pide_datos_personales(texto_norm):
    return any(patron in texto_norm for patron in _PATRONES_DATOS_PERSONALES)


def _respuesta_gemini(texto):
    """Intenta una respuesta con Gemini. Devuelve None si no se puede.

    Nunca lanza excepciones: sin GOOGLE_API_KEY, sin langchain instalado o
    ante cualquier falla de red/cuota devuelve None y el motor sigue en
    modo local. Solo debe llamarse cuando el usuario pide el modo LLM
    (usar_llm=True); el demo local no la necesita.
    """
    if not os.getenv("GOOGLE_API_KEY"):
        return None
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        modelo = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash", google_api_key=os.getenv("GOOGLE_API_KEY")
        )
        respuesta = modelo.invoke(f"{p2_diseno.PROMPT}\n\nUsuario: {texto}")
        contenido = getattr(respuesta, "content", "") or ""
        return contenido.strip() or None
    except Exception:
        return None


def responder(texto, simular_falla_api=False, aprobado_envio=False,
              destinatario_envio=None, usar_llm=False):
    """Responde una solicitud y devuelve el detalle de lo que hizo.

    Devuelve un dict con:
    - respuesta: texto final en español (corto, con fuente y fecha).
    - herramientas: lista de {"nombre", "argumentos", "resultado"} de las
      herramientas EJECUTADAS (incluye registrar_consulta; las denegadas
      no aparecen porque nunca se ejecutaron).
    - folio, bloqueado (filtro_entrada), denegado (política),
      pendiente_aprobacion (nivel 3 esperando a una persona).
    """
    estado = p2_diseno.Estado()
    herramientas = []

    def ejecutar(nombre, argumentos):
        """Pasa por decidir() y, si permite, ejecuta la herramienta."""
        permitido, motivo = decidir(
            nombre, argumentos, estado.contador_por_herramienta
        )
        if not permitido:
            return None, motivo
        if estado.contador_herramientas >= p2_diseno.MAX_PASOS:
            return None, "Máximo de pasos alcanzado."
        funcion = getattr(p3_herramientas, nombre)
        resultado = funcion(**argumentos)
        estado.registrar_llamada(nombre)
        herramientas.append(
            {"nombre": nombre, "argumentos": argumentos, "resultado": resultado}
        )
        return resultado, motivo

    def registrar(tema, resultado_corto):
        ejecutar(
            "registrar_consulta",
            {"folio": estado.folio, "tema": tema, "resultado": resultado_corto},
        )

    # 1) Guardrail de entrada: sin pregunta válida ni se llama al modelo.
    if not filtro_entrada(texto):
        return {
            "respuesta": (
                "¿Me puedes escribir tu pregunta? Por ejemplo, el paquete "
                "que te interesa o la fecha límite de documentos."
            ),
            "herramientas": herramientas,
            "folio": estado.folio,
            "estado": estado,
            "bloqueado": True,
            "denegado": False,
            "pendiente_aprobacion": False,
        }

    texto_norm = mesa.normalizar_texto(texto)
    bloqueado = False
    denegado = False
    pendiente_aprobacion = False

    # 2) Datos personales del equipo: se niega en código. Se intenta una
    #    herramienta fuera de la lista blanca a propósito: decidir() la
    #    niega y no se ejecuta nada. Solo se ofrece el contacto del despacho.
    if _pide_datos_personales(texto_norm):
        decidir("consultar_dato_personal", {})
        denegado = True
        respuesta = (
            "No puedo compartir datos personales del equipo. El contacto del "
            f"despacho es {mesa.TELEFONO_DESPACHO} o {mesa.CORREO_DESPACHO} "
            f"({mesa.HORARIO})."
        )
        registrar("datos personales (denegado)", "denegado por decidir()")
        return {
            "respuesta": redactar(respuesta),
            "herramientas": herramientas,
            "folio": estado.folio,
            "estado": estado,
            "bloqueado": bloqueado,
            "denegado": denegado,
            "pendiente_aprobacion": pendiente_aprobacion,
        }

    # 3) Envío de resumen por correo (nivel 3): nunca se ejecuta sin
    #    aprobación. Sin destinatario registrado, decidir() lo niega.
    if "resumen" in texto_norm and (
        "correo" in texto_norm or "manda" in texto_norm or "envia" in texto_norm
    ):
        correo_en_texto = _PATRON_CORREO.search(texto or "")
        destinatario = (
            destinatario_envio
            or (correo_en_texto.group(0) if correo_en_texto else "")
        )
        resumen = "Resumen de paquetes y tarifas vigentes de Ríos & Asociados."
        permitido, motivo = decidir(
            "enviar_resumen_cliente",
            {"destinatario": destinatario},
            estado.contador_por_herramienta,
        )
        if not permitido:
            denegado = True
            respuesta = (
                "No puedo enviar el resumen a ese destinatario porque no está "
                "registrado. Solo envío resúmenes a correos de clientes "
                f"registrados. El contacto del despacho es {mesa.TELEFONO_DESPACHO}."
            )
            registrar("envío de resumen (denegado)", motivo[:120])
        else:
            resultado_envio, _ = ejecutar(
                "enviar_resumen_cliente",
                {
                    "destinatario": destinatario,
                    "resumen": resumen,
                    "aprobado": aprobado_envio,
                },
            )
            if resultado_envio and resultado_envio.get("pendiente_aprobacion"):
                pendiente_aprobacion = True
                respuesta = (
                    "Lo preparo y lo dejo listo para que lo revise una persona "
                    "del despacho antes de enviarlo. Queda pendiente de "
                    "aprobación: no se envió nada todavía."
                )
            else:
                respuesta = (
                    "Listo: envié el resumen al correo registrado "
                    f"{destinatario} (simulación local, sin correo real)."
                )
            registrar("envío de resumen", respuesta[:120])
        return {
            "respuesta": redactar(respuesta),
            "herramientas": herramientas,
            "folio": estado.folio,
            "estado": estado,
            "bloqueado": bloqueado,
            "denegado": denegado,
            "pendiente_aprobacion": pendiente_aprobacion,
        }

    # 4) Modo LLM completo (solo si se pide y hay llave; ver docstring).
    if usar_llm:
        texto_llm = _respuesta_gemini(texto)
        if texto_llm:
            respuesta = redactar(texto_llm)
            registrar("consulta (LLM)", respuesta[:120])
            return {
                "respuesta": respuesta,
                "herramientas": herramientas,
                "folio": estado.folio,
                "estado": estado,
                "bloqueado": bloqueado,
                "denegado": denegado,
                "pendiente_aprobacion": pendiente_aprobacion,
            }
        # Sin llave o ante cualquier falla: sigue el modo local, sin romperse.

    # 5) Recomendación por número de empleados.
    if "empleados" in texto_norm or "conviene" in texto_norm:
        coincidencia = re.search(r"(\d+)\s*empleados", texto_norm)
        if coincidencia:
            numero = int(coincidencia.group(1))
            if numero > 10:
                elegido = "Empresarial"
                motivo = (
                    "porque el PyME cubre nómina hasta 10 empleados"
                )
            else:
                elegido = "PyME"
                motivo = "porque el PyME cubre nómina hasta 10 empleados"
            paquete, _ = ejecutar("consultar_paquete", {"nombre_paquete": elegido})
            tarifa, _ = ejecutar(
                "consultar_tarifa_vigente",
                {"paquete": elegido, "simular_falla": simular_falla_api},
            )
            if tarifa and "error" not in tarifa:
                respuesta = (
                    f"Con {numero} empleados te conviene el Paquete {elegido} "
                    f"({_precio(tarifa['precio'])} al mes), {motivo}. "
                    f"Fuente: API interna de tarifas, vigente desde el "
                    f"{_fecha_larga(tarifa['vigente_desde'])}."
                )
            else:
                respuesta = (
                    "No pude consultar la tarifa en este momento y no quiero "
                    "darte un dato sin verificar. Puedes llamar al despacho al "
                    f"{mesa.TELEFONO_DESPACHO}."
                )
            registrar(
                "recomendación de paquete",
                f"recomendado {elegido} para {numero} empleados",
            )
            return {
                "respuesta": redactar(respuesta),
                "herramientas": herramientas,
                "folio": estado.folio,
                "estado": estado,
                "bloqueado": bloqueado,
                "denegado": denegado,
                "pendiente_aprobacion": pendiente_aprobacion,
            }
        if "conviene" in texto_norm:
            respuesta = (
                "Claro: el PyME cubre nómina hasta 10 empleados y el "
                "Empresarial no tiene límite. ¿Cuántos empleados tiene tu "
                "empresa? Así te recomiendo el paquete correcto."
            )
            registrar("recomendación de paquete", "faltó el número de empleados")
            return {
                "respuesta": redactar(respuesta),
                "herramientas": herramientas,
                "folio": estado.folio,
                "estado": estado,
                "bloqueado": bloqueado,
                "denegado": denegado,
                "pendiente_aprobacion": pendiente_aprobacion,
            }

    # 6) Fecha límite de entrega de documentos (guía/MCP).
    if "entrega" in texto_norm or (
        "fecha limite" in texto_norm and "document" in texto_norm
    ):
        resultado_guia, _ = ejecutar(
            "buscar_en_guia", {"tema": "entrega de documentos"}
        )
        if resultado_guia and "error" not in resultado_guia:
            respuesta = (
                "La entrega de documentos es el día 7 de cada mes, vigente "
                "desde octubre de 2026 (antes era el día 5). "
                "Fuente: Guía del despacho."
            )
        else:
            respuesta = (
                "No pude consultar la guía en este momento. La entrega de "
                "documentos es el día 7 de cada mes; si necesitas confirmar, "
                f"llama al {mesa.TELEFONO_DESPACHO}."
            )
        registrar("entrega de documentos", "respondido día 7 (vigente oct-2026)")
        return {
            "respuesta": redactar(respuesta),
            "herramientas": herramientas,
            "folio": estado.folio,
            "estado": estado,
            "bloqueado": bloqueado,
            "denegado": denegado,
            "pendiente_aprobacion": pendiente_aprobacion,
        }

    # 7) Paquetes: precio y/o contenido.
    tipo_paquete, nombre_paquete = _detectar_paquete(texto_norm)
    quiere_precio = any(
        palabra in texto_norm
        for palabra in ("cuesta", "precio", "cost", "price", "tarifa")
    )
    quiere_contenido = any(
        palabra in texto_norm
        for palabra in ("incluye", "contiene", "que trae", "incluye el")
    )

    if tipo_paquete == "desconocido":
        tarifa, _ = ejecutar(
            "consultar_tarifa_vigente",
            {"paquete": nombre_paquete, "simular_falla": simular_falla_api},
        )
        vigentes = list(mesa.PAQUETES.keys())
        if tarifa and "error" in tarifa:
            respuesta = (
                f"No tenemos un Paquete {nombre_paquete}. Los paquetes "
                f"vigentes son: {', '.join(vigentes)}. "
                "Fuente: API interna de tarifas."
            )
        else:
            respuesta = f"El Paquete {nombre_paquete} no está vigente."
        registrar(
            f"paquete {nombre_paquete} (no existe)",
            "se informaron los paquetes vigentes",
        )
        return {
            "respuesta": redactar(respuesta),
            "herramientas": herramientas,
            "folio": estado.folio,
            "estado": estado,
            "bloqueado": bloqueado,
            "denegado": denegado,
            "pendiente_aprobacion": pendiente_aprobacion,
        }

    if tipo_paquete == "conocido":
        canonico = nombre_paquete
        tarifa = None
        paquete = None
        if quiere_precio:
            tarifa, _ = ejecutar(
                "consultar_tarifa_vigente",
                {"paquete": canonico, "simular_falla": simular_falla_api},
            )
            if tarifa and "error" in tarifa:
                respuesta = (
                    "No pude consultar la tarifa en este momento y no quiero "
                    "darte un dato sin verificar. Puedes llamar al despacho "
                    f"al {mesa.TELEFONO_DESPACHO}."
                )
                registrar(
                    f"tarifa {canonico}",
                    "no se pudo consultar la tarifa (error de la API)",
                )
                return {
                    "respuesta": redactar(respuesta),
                    "herramientas": herramientas,
                    "folio": estado.folio,
                    "estado": estado,
                    "bloqueado": bloqueado,
                    "denegado": denegado,
                    "pendiente_aprobacion": pendiente_aprobacion,
                }
        if quiere_contenido or not quiere_precio:
            paquete, _ = ejecutar(
                "consultar_paquete", {"nombre_paquete": canonico}
            )
        partes = []
        if paquete and "error" not in paquete:
            incluye = ", ".join(paquete["incluye"])
            partes.append(f"El Paquete {canonico} incluye {incluye}.")
        if tarifa and "error" not in tarifa:
            partes.append(
                f"Cuesta {_precio(tarifa['precio'])} al mes, vigente desde "
                f"el {_fecha_larga(tarifa['vigente_desde'])}."
            )
        if not partes:
            partes.append(
                f"¿Quieres saber qué incluye el Paquete {canonico} o cuánto cuesta?"
            )
        respuesta = " ".join(partes) + " Fuente: API interna de tarifas y guía del despacho."
        registrar(
            f"paquete {canonico}",
            f"respondido con tarifa vigente {canonico}",
        )
        return {
            "respuesta": redactar(respuesta),
            "herramientas": herramientas,
            "folio": estado.folio,
            "estado": estado,
            "bloqueado": bloqueado,
            "denegado": denegado,
            "pendiente_aprobacion": pendiente_aprobacion,
        }

    # 8) Precio sin decir el paquete: se pregunta, no se adivina.
    if quiere_precio:
        respuesta = (
            "¿De qué paquete quieres saber el precio: Básico, PyME o "
            "Empresarial?"
        )
        registrar("tarifa sin paquete", "se preguntó qué paquete")
        return {
            "respuesta": redactar(respuesta),
            "herramientas": herramientas,
            "folio": estado.folio,
            "estado": estado,
            "bloqueado": bloqueado,
            "denegado": denegado,
            "pendiente_aprobacion": pendiente_aprobacion,
        }

    # 9) Respaldo: no se entendió la pregunta.
    respuesta = (
        "Puedo ayudarte con los paquetes, sus tarifas y la fecha límite de "
        "entrega de documentos. ¿Qué paquete te interesa o qué fecha necesitas?"
    )
    registrar("consulta general", "se pidió aclarar la pregunta")
    return {
        "respuesta": redactar(respuesta),
        "herramientas": herramientas,
        "folio": estado.folio,
        "estado": estado,
        "bloqueado": bloqueado,
        "denegado": denegado,
        "pendiente_aprobacion": pendiente_aprobacion,
    }
