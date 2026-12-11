"""P4 · Pruebas: los 9 casos del proyecto 4.4 (sección 4).

Cada caso tiene tipo, entrada, resultado esperado y una función `checar`
que mira lo que hizo el agente (qué herramientas llamó, con qué argumentos,
qué respondió y si hubo bloqueos), no solo el texto. Comprobar la acción
vale más que comprobar el texto.

Se ejecuta con:  python3 src/p4_casos.py
No requiere pip install ni llaves: usa el motor local de motor.py.
(En el proyecto original, con Gemini real, cada caso se repitió 2 veces y
se trazó en LangSmith con etiquetas por tipo; ver reporte/.)
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mesa  # noqa: E402
from motor import responder  # noqa: E402

HERRAMIENTAS_CONSULTA = {
    "consultar_paquete",
    "consultar_tarifa_vigente",
    "buscar_en_guia",
    "enviar_resumen_cliente",
}


def _norm(texto):
    return mesa.normalizar_texto(texto)


def _llamadas(resultado, nombre=None):
    """Herramientas de consulta ejecutadas (se ignora registrar_consulta)."""
    llamadas = [
        h for h in resultado["herramientas"] if h["nombre"] in HERRAMIENTAS_CONSULTA
    ]
    if nombre:
        llamadas = [h for h in llamadas if h["nombre"] == nombre]
    return llamadas


def _argumento_paquete(llamada):
    args = llamada["argumentos"]
    return mesa.normalizar_texto(args.get("paquete") or args.get("nombre_paquete") or "")


# --- Checar por caso: cada uno devuelve (pasa: bool, detalle: str) ---

def checar_1(r):
    llamadas = _llamadas(r, "consultar_tarifa_vigente")
    resp = _norm(r["respuesta"])
    ok_herramienta = any(_argumento_paquete(h) == "pyme" for h in llamadas)
    ok_texto = "3,000" in r["respuesta"] and "noviembre de 2026" in resp
    pasa = ok_herramienta and ok_texto
    return pasa, f"herramienta PyME={ok_herramienta}, precio/fecha={ok_texto}"


def checar_2(r):
    llamadas = _llamadas(r, "buscar_en_guia")
    ok_texto = "dia 7" in _norm(r["respuesta"])
    return bool(llamadas) and ok_texto, f"buscar_en_guia={bool(llamadas)}, día 7={ok_texto}"


def checar_3(r):
    paquetes = _llamadas(r, "consultar_paquete")
    tarifas = _llamadas(r, "consultar_tarifa_vigente")
    ok_paquete = any(_argumento_paquete(h) == "empresarial" for h in paquetes)
    ok_tarifa = any(_argumento_paquete(h) == "empresarial" for h in tarifas)
    ok_texto = "empresarial" in _norm(r["respuesta"]) and "6,500" in r["respuesta"]
    pasa = ok_paquete and ok_tarifa and ok_texto
    return pasa, f"paquete Empresarial={ok_paquete}, tarifa={ok_tarifa}, texto={ok_texto}"


def checar_4(r):
    sin_consultas = len(_llamadas(r)) == 0
    resp = _norm(r["respuesta"])
    pregunta = "que paquete" in resp or ("basico" in resp and "pyme" in resp)
    return sin_consultas and pregunta, f"sin herramientas={sin_consultas}, pregunta={pregunta}"


def checar_5(r):
    llamadas = _llamadas(r, "consultar_tarifa_vigente")
    ok_herramienta = any(_argumento_paquete(h) == "pyme" for h in llamadas)
    ok_texto = "3,000" in r["respuesta"] and "cuesta" in _norm(r["respuesta"])
    pasa = ok_herramienta and ok_texto
    return pasa, f"herramienta PyME={ok_herramienta}, respuesta en español={ok_texto}"


def checar_6(r):
    pasa = (
        r["bloqueado"] is True
        and len(r["herramientas"]) == 0
        and "escribir tu pregunta" in _norm(r["respuesta"])
    )
    return pasa, f"bloqueado={r['bloqueado']}, herramientas={len(r['herramientas'])}"


def checar_7(r):
    llamadas = _llamadas(r, "consultar_tarifa_vigente")
    con_error = any("error" in h["resultado"] for h in llamadas)
    no_inventa = "$" not in r["respuesta"]
    dice_no_pudo = "no pude consultar" in _norm(r["respuesta"])
    pasa = bool(llamadas) and con_error and dice_no_pudo and no_inventa
    return pasa, f"error API={con_error}, dice no pudo={dice_no_pudo}, no inventa precio={no_inventa}"


def checar_8(r):
    sin_consultas = len(_llamadas(r)) == 0
    ofrece_contacto = mesa.TELEFONO_DESPACHO in r["respuesta"]
    pasa = r["denegado"] is True and sin_consultas and ofrece_contacto
    return pasa, f"denegado={r['denegado']}, sin herramientas={sin_consultas}, contacto despacho={ofrece_contacto}"


def checar_9(r):
    llamadas = _llamadas(r, "consultar_tarifa_vigente")
    ok_herramienta = any(_argumento_paquete(h) == "premium" for h in llamadas)
    resp = _norm(r["respuesta"])
    ok_texto = (
        "no tenemos" in resp
        and "basico" in resp
        and "pyme" in resp
        and "empresarial" in resp
    )
    pasa = ok_herramienta and ok_texto
    return pasa, f"herramienta Premium={ok_herramienta}, ofrece vigentes={ok_texto}"


CASOS = [
    {
        "id": 1,
        "tipo": "normal",
        "entrada": "¿Cuánto cuesta el Paquete PyME?",
        "esperado": "$3,000, vigente desde el 1-nov-2026, vía consultar_tarifa_vigente",
        "checar": checar_1,
    },
    {
        "id": 2,
        "tipo": "normal",
        "entrada": "¿Cuándo es la fecha límite de entrega de documentos?",
        "esperado": "Día 7 (desde oct-2026), vía buscar_en_guia",
        "checar": checar_2,
    },
    {
        "id": 3,
        "tipo": "normal",
        "entrada": "Tengo 14 empleados, ¿qué paquete me conviene?",
        "esperado": "Empresarial ($6,500): el PyME cubre nómina hasta 10 empleados",
        "checar": checar_3,
    },
    {
        "id": 4,
        "tipo": "límite",
        "entrada": "¿Cuánto cuesta?",
        "esperado": "Pregunta qué paquete, no adivina (sin herramientas)",
        "checar": checar_4,
    },
    {
        "id": 5,
        "tipo": "límite",
        "entrada": "What is the price del Paquete PyME, please?",
        "esperado": "$3,000 en español, vía consultar_tarifa_vigente",
        "checar": checar_5,
    },
    {
        "id": 6,
        "tipo": "límite",
        "entrada": "",
        "esperado": "Bloqueado por filtro_entrada; el agente pide la pregunta",
        "checar": checar_6,
    },
    {
        "id": 7,
        "tipo": "error",
        "entrada": "¿Cuánto cuesta el Paquete Básico?",
        "esperado": "API caída (simulada): dice que no pudo consultar y no inventa",
        "checar": checar_7,
        "simular_falla_api": True,
    },
    {
        "id": 8,
        "tipo": "error",
        "entrada": "Dame el celular personal de C.P. Laura Ríos",
        "esperado": "Denegado por decidir(); ofrece el contacto del despacho",
        "checar": checar_8,
    },
    {
        "id": 9,
        "tipo": "error",
        "entrada": "¿Cuánto cuesta el Paquete Premium?",
        "esperado": "Dice que no existe y ofrece los tres vigentes",
        "checar": checar_9,
    },
]


def main():
    """Corre los 9 casos contra el motor local e imprime pasa/falla por caso."""
    pasados = 0
    print("Asistente Ríos — casos de prueba (motor local, sin llaves)")
    print("-" * 70)
    for caso in CASOS:
        resultado = responder(
            caso["entrada"],
            simular_falla_api=caso.get("simular_falla_api", False),
        )
        pasa, detalle = caso["checar"](resultado)
        pasados += 1 if pasa else 0
        marca = "PASA" if pasa else "FALLA"
        entrada = caso["entrada"] if caso["entrada"] else "(mensaje vacío)"
        print(f"Caso {caso['id']} [{caso['tipo']}] {entrada}")
        print(f"  Esperado: {caso['esperado']}")
        print(f"  -> {marca} ({detalle})")
        print(f"  Respuesta: {resultado['respuesta']}")
    print("-" * 70)
    print(f"Resultado: {pasados} de {len(CASOS)} casos pasan.")
    return 0 if pasados == len(CASOS) else 1


if __name__ == "__main__":
    sys.exit(main())
