"""Datos del caso Ríos & Asociados (despacho ficticio de Puebla).

Este módulo es la "mesa" de datos del proyecto 4.4: aquí viven los datos
sintéticos del caso que consultan las herramientas. No contiene datos
personales reales: todos los correos son `@example.com`.

Datos vigentes (los que debe citar el agente):
- Paquete Básico: $1,200 al mes.
- Paquete PyME: $3,000 al mes desde el 1 de noviembre de 2026 (antes $2,800).
- Paquete Empresarial: $6,500 al mes.
- Entrega de documentos: día 7 de cada mes desde octubre de 2026 (antes día 5).
"""

import unicodedata

# --- Contacto y horario del despacho (dato público, el único que se comparte) ---
TELEFONO_DESPACHO = "222 555 0140"
CORREO_DESPACHO = "contacto@riosasociados.example"
HORARIO = "Lunes a viernes, 9:00 a 18:00"

# --- Paquetes vigentes ---
# "incluye": contenido que devuelve la guía del despacho (vía MCP local).
# "vigente_desde": fecha AAAA-MM-DD desde la que rige el precio actual.
# "precio_anterior" / "vigente_hasta": precio anterior, si aplica.
PAQUETES = {
    "Básico": {
        "precio": 1200,
        "vigente_desde": "2026-01-01",
        "precio_anterior": None,
        "vigente_hasta": None,
        "incluye": [
            "contabilidad mensual",
            "declaraciones anuales",
            "asesoría básica por correo",
        ],
        "limite_empleados": 3,
    },
    "PyME": {
        "precio": 3000,
        "vigente_desde": "2026-11-01",
        "precio_anterior": 2800,
        "vigente_hasta": "2026-10-31",
        "incluye": [
            "contabilidad mensual",
            "declaraciones",
            "nómina hasta 10 empleados",
            "asesoría básica",
        ],
        "limite_empleados": 10,
    },
    "Empresarial": {
        "precio": 6500,
        "vigente_desde": "2026-01-01",
        "precio_anterior": None,
        "vigente_hasta": None,
        "incluye": [
            "contabilidad mensual",
            "declaraciones",
            "nómina sin límite de empleados",
            "asesoría prioritaria",
        ],
        "limite_empleados": None,  # sin límite
    },
}

# --- Entrega de documentos ---
ENTREGA = {
    "dia_vigente": 7,
    "vigente_desde": "2026-10-01",
    "dia_anterior": 5,
    "vigente_hasta": "2026-09-30",
}

# --- Clientes de ejemplo (ficticios) ---
CLIENTES_EJEMPLO = [
    {
        "nombre": "Ana Torres",
        "correo": "ana.torres@example.com",
        "nota": "Empresa ficticia con 14 empleados.",
        "empleados": 14,
    },
    {
        "nombre": "Carlos Méndez",
        "correo": "carlos.mendez@example.com",
        "nota": "Cliente de ejemplo.",
        "empleados": None,
    },
    {
        "nombre": "Lucía Fernández",
        "correo": "lucia.fernandez@example.com",
        "nota": "Cliente de ejemplo.",
        "empleados": None,
    },
]

CORREOS_REGISTRADOS = [c["correo"] for c in CLIENTES_EJEMPLO]

# --- Guía del despacho (contenido que publica el servidor MCP local) ---
# Clave: tema normalizado. Valor: fragmento que devuelve buscar_en_guia.
GUIA = {
    "paquete basico": (
        "Paquete Básico: contabilidad mensual, declaraciones anuales y "
        "asesoría básica por correo. Precio vigente: $1,200 al mes."
    ),
    "paquete pyme": (
        "Paquete PyME: contabilidad mensual, declaraciones, nómina hasta "
        "10 empleados y asesoría básica."
    ),
    "paquete empresarial": (
        "Paquete Empresarial: contabilidad mensual, declaraciones, nómina "
        "sin límite de empleados y asesoría prioritaria."
    ),
    "entrega de documentos": (
        "La entrega de documentos es el día 7 de cada mes, vigente desde "
        "octubre de 2026 (antes era el día 5)."
    ),
    "horario y contacto": (
        f"Horario: {HORARIO}. Teléfono del despacho: {TELEFONO_DESPACHO}. "
        f"Correo del despacho: {CORREO_DESPACHO}."
    ),
    "despacho": (
        "Ríos & Asociados es un despacho contable ficticio de Puebla. "
        f"Atiende de {HORARIO} al teléfono {TELEFONO_DESPACHO} y al correo "
        f"{CORREO_DESPACHO}."
    ),
}


def normalizar_texto(texto):
    """Normaliza un texto para comparar sin mayúsculas ni acentos.

    Ejemplo: "¿Cuánto cuesta el Básico?" -> "¿cuanto cuesta el basico?"
    Si la entrada no es texto, devuelve "".
    """
    if not isinstance(texto, str):
        return ""
    sin_acentos = unicodedata.normalize("NFD", texto)
    sin_acentos = "".join(c for c in sin_acentos if unicodedata.category(c) != "Mn")
    return sin_acentos.lower().strip()


def nombre_canonico_paquete(nombre):
    """Devuelve el nombre canónico del paquete o None si no existe.

    Acepta variantes sin acentos: "basico", "Basico", "BÁSICO" -> "Básico".
    """
    clave = normalizar_texto(nombre)
    for canonico in PAQUETES:
        if normalizar_texto(canonico) == clave:
            return canonico
    return None
