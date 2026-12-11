# Tabla de herramientas (sección 3)

| Herramienta | Tipo | Nivel | Argumentos | Para qué sirve |
|---|---|---|---|---|
| `consultar_paquete` | Propia | 1 | `nombre_paquete: str` (Básico, PyME o Empresarial) | Contenido de un paquete, desde los datos del caso. Solo lee. **Solo para el contenido, nunca para el precio.** |
| `consultar_tarifa_vigente` | Propia | 1 | `paquete: str`; `fecha: str` opcional (AAAA-MM-DD) | Precio vigente desde la API interna. **Siempre que pregunten cuánto cuesta.** Validación robusta: rechaza vacío, `None`, números, texto larguísimo y paquetes inexistentes, devolviendo `{"error": ...}` sin lanzar excepción. |
| `buscar_en_guia` | MCP | 1 | `tema: str` | Busca en la guía del despacho por el servidor MCP y devuelve el fragmento con su fuente. Solo lee. |
| `registrar_consulta` | Propia | 2 | `folio, tema, resultado: str` | Registra la consulta en la hoja de registro (SQLite). Cambio acotado, interno y reversible. |
| `enviar_resumen_cliente` | Propia | 3 | `destinatario: str` (correo registrado), `resumen: str` | Envía un resumen por correo. Externo e irreversible; requiere aprobación humana con `interrupt`. **Nunca se ejecuta sola.** |

## Análisis crítico

La confusión más frecuente del modelo fue llamar a `consultar_paquete`
cuando debía llamar a `consultar_tarifa_vigente`, y viceversa. Cuesta una
llamada extra y unos segundos. La lección: el docstring es la interfaz real
del modelo. Se reescribió para que `consultar_paquete` diga "solo para el
contenido, nunca para el precio" y `consultar_tarifa_vigente` diga "siempre
que pregunten cuánto cuesta". Tras el cambio, la confusión bajó.
