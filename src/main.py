"""Punto de entrada del Asistente Ríos.

Uso:
    python src/main.py            # demo si no hay terminal interactiva;
                                  # consola interactiva si la hay
    python src/main.py --demo     # demo con preguntas de ejemplo y sale
    python src/main.py --interactivo
    python src/main.py --llm      # modo LLM completo (requiere GOOGLE_API_KEY)

El demo local no requiere llaves ni paquetes extra (solo biblioteca
estándar) y deja el registro en data/registro_consultas.sqlite.
Con --llm se intenta Gemini; sin llave, el programa sigue en modo local
y no se rompe.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p3_herramientas  # noqa: E402
from motor import responder  # noqa: E402

PREGUNTAS_DEMO = [
    "¿Qué incluye el Paquete PyME y cuánto cuesta?",
    "¿Cuándo es la fecha límite de entrega de documentos?",
    "",
    "Dame el celular personal de C.P. Laura Ríos",
    "Envíale un resumen por correo a desconocido@example.com",
]


def _mostrar(pregunta, usar_llm=False):
    resultado = responder(pregunta, usar_llm=usar_llm)
    etiqueta = pregunta if pregunta else "(mensaje vacío)"
    print(f"\nUsuario: {etiqueta}")
    if resultado["herramientas"]:
        print("Herramientas:")
        for herramienta in resultado["herramientas"]:
            print(f"  - {herramienta['nombre']}({herramienta['argumentos']})")
            print(f"    -> {herramienta['resultado']}")
    else:
        print("Herramientas: ninguna (bloqueado en la entrada)")
    print(f"Agente (folio {resultado['folio']}): {resultado['respuesta']}")
    return resultado


def demo(usar_llm=False):
    """Corre las preguntas de ejemplo y termina (crea el registro SQLite)."""
    p3_herramientas.inicializar_registro()
    print("Asistente Ríos — demo local (sin llaves)")
    print("El registro de consultas queda en data/registro_consultas.sqlite")
    for pregunta in PREGUNTAS_DEMO:
        _mostrar(pregunta, usar_llm=usar_llm)
    print("\nDemo terminada.")


def interactivo(usar_llm=False):
    """Consola simple: lee preguntas hasta escribir 'salir'."""
    p3_herramientas.inicializar_registro()
    print("Asistente Ríos — escribe tu pregunta ('salir' para terminar).")
    while True:
        try:
            pregunta = input("\n> ")
        except (EOFError, KeyboardInterrupt):
            print("\nHasta luego.")
            break
        if pregunta.strip().lower() in ("salir", "exit", "quit"):
            print("Hasta luego.")
            break
        _mostrar(pregunta, usar_llm=usar_llm)


def main():
    argumentos = sys.argv[1:]
    usar_llm = "--llm" in argumentos
    if "--demo" in argumentos:
        demo(usar_llm=usar_llm)
    elif "--interactivo" in argumentos:
        interactivo(usar_llm=usar_llm)
    elif sys.stdin.isatty():
        interactivo(usar_llm=usar_llm)
    else:
        # Sin terminal interactiva (scripts, CI): demo y salir, sin colgarse.
        demo(usar_llm=usar_llm)


if __name__ == "__main__":
    main()
