# Validación de un catálogo para un recomendador, con una skill y MCP

Seminario *GenAI para Ciencia de Datos* · Trabajo práctico, opción 3 · Autoría: [COMPLETAR]

## 1. Qué se automatiza
La fase es la **validación de datos** previa al uso de un modelo. El caso es Hilván, un recomendador de conjuntos de ropa que trabaja con un catálogo sintético: 80 productos, 8 categorías y 5 talles.

La pregunta es si el catálogo alcanza para recomendar. Contar stock no la responde: hay 5 sacos con stock en talle M, pero ninguno sirve para un casamiento de noche en verano. Quien use ese talle se queda sin saco, por bueno que sea el modelo.

## 2. Diseño

| Capa | Qué aporta | Implementación |
|---|---|---|
| Acceso | Leer el catálogo | Servidor MCP de MongoDB 3.5.0, en solo lectura |
| Conocimiento | Qué exige cada evento | `references/reglas.json` |
| Cálculo | Cobertura y veredicto | `scripts/cobertura.py` |
| Procedimiento | Cuándo y cómo usar lo anterior | `SKILL.md` |
| Interpretación | Qué significa y qué corregir | Claude Code |

El recorrido es: el agente exporta el catálogo por MCP, el script lo lee y calcula, y el agente explica el resultado.

El script cuenta cuántos productos se pueden ofrecer en cada combinación de evento, temporada, categoría y talle (640 en total). Aplica las mismas reglas que el recomendador: formalidad mínima del evento, temporada y stock en ese talle.

| Productos disponibles | Significado | Veredicto si ocurre |
|---|---|---|
| 0 | Hueco: no hay nada para ofrecer | No apto |
| 1 | Sin alternativa si se agota o no gusta | Con riesgos |
| 2 o más | Cubierto | Apto |

Decisiones principales:
- **El modelo no calcula ni copia datos.** El script lee directamente el archivo que exporta el MCP.
- **Las reglas están en un solo archivo.** Si cambia la formalidad de un evento, se edita `reglas.json` y no el código.
- **Los datos incompletos cortan el proceso.** Si falta la formalidad o el stock de un producto, el script informa cuál y no da veredicto.
- **El límite de solo lectura está en el servidor.** Una instrucción de la skill se podría ignorar.

## 3. Evaluación: dos versiones

**Versión 1: reporte de stock.** Sin la skill, el agente llegó a los mismos números. La skill solo aportó un formato fijo, las consultas para verificar y menos llamadas (6 contra 12). Además, el reporte decía que ninguna combinación de categoría y talle estaba en cero: era correcto, pero daba una falsa tranquilidad.

**Versión 2: validación para el recomendador.** Se sumaron las reglas y el script. Se hizo la misma pregunta con y sin skill, en sesiones nuevas, tres veces por lado y con acceso a los mismos datos:

> ¿Está listo el catálogo para el recomendador de conjuntos? ¿Qué pedidos van a fallar, por evento, temporada y talle?

| | Sin skill | Con skill |
|---|---|---|
| Huecos detectados, de 22 | 4 | **22** |
| Huecos informados que no existen | 5 | **0** |
| Reglas | Supuestas, y lo aclara | Las del recomendador |
| Incluye el cálculo para repetirlo | No | Sí |
| Tiempo | 50 a 58 s | 23 a 24 s |
| Llamadas a herramientas | 12 a 15 | 6 |

Los huecos detectados y los inexistentes fueron los mismos en las tres corridas de cada lado.

**Activación:** la skill se activó sola en los cuatro pedidos sobre stock y no se activó en una pregunta de otro tema.

**Permisos:** el servidor no ofrece herramientas para modificar documentos y rechaza las agregaciones que escriben (`$out`).

El método, el conteo y las respuestas completas están en [`evaluacion/v2/evaluacion.md`](evaluacion/v2/evaluacion.md). La versión 1 se conserva en [`evaluacion/v1/`](evaluacion/v1/evaluacion.md).

## 4. Qué muestran los datos
El catálogo **no está apto**: hay 22 huecos y 62 combinaciones con un solo producto, sobre 640.

| Evento | Temporada | Sin ningún producto |
|---|---|---|
| Gala | Verano | Vestido en todos los talles; saco XS, S y M; zapatos XS y M; blusa XL |
| Gala | Invierno | Saco XS y M; zapatos XS y M; vestido L; blusa XL |
| Casamiento de noche y graduación | Verano | Saco XS y M |
| Bautismo | Verano | Saco M |

Los talles XS y M concentran 15 de los 22 huecos. Cumpleaños y fiesta casual están cubiertos todo el año.

Estos valores se reproducen sin LLM con `python3 scripts/referencia.py --cobertura`, y coinciden con los que da el código del recomendador.

## 5. Problemas encontrados
**El servidor MCP no conectaba.** Con `mongodb-mcp-server@latest`, Claude Code cortó dos veces a los 30 segundos. El mismo servidor, iniciado a mano, respondió en 14,3 segundos la primera vez y en 0,7 la segunda. La causa más probable es la descarga del paquete durante la conexión, aunque no está confirmada. Por eso la versión quedó fija y el README indica descargarlo antes.

**La base no tenía formalidad ni temporada.** Esos campos estaban en el archivo del catálogo, pero no en MongoDB. Se agregaron para las dos carpetas, para que la comparación fuera justa.

## 6. Limitaciones
- **Es un mejor caso.** No considera presupuesto, color ni estilo, así que en la práctica pueden fallar más pedidos.
- **Mide prendas, no conjuntos.** Que falte un saco no impide recomendar un vestido. Sin la skill, el agente sí razonó sobre conjuntos completos; es la mejora más clara para una próxima versión.
- **Las reglas son una copia.** Si cambian en el recomendador, hay que actualizar `reglas.json`.
- **La prueba es chica:** un catálogo sintético, un modelo, una pregunta y tres corridas por lado. Los huecos ya se conocían al diseñar la versión 2.
- **No mide equidad.** Muestra qué talles quedan sin opciones, pero no analiza personas ni demanda.

## 7. Conclusiones
- **Una skill aporta poco si solo describe lo que el agente ya sabe hacer.** En la versión 1, los números fueron los mismos con y sin ella.
- **La diferencia aparece cuando suma conocimiento que no está en los datos.** Sin las reglas, el agente razonó bien sobre supuestos que no eran los del sistema.
- **Cada parte hace lo suyo:** el MCP da acceso, el script calcula, la skill aporta las reglas y el modelo interpreta.
- **Comparar con y sin skill cambió el diseño.** Sin esa prueba, la versión 1 habría parecido suficiente.
