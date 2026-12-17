# Evaluación de la versión 1

La skill evaluada acá es [`SKILL.md`](SKILL.md), que solo informa el stock. MongoDB todavía no tenía los campos de `metadata`.

Cada prueba se debe hacer en una **sesión nueva** de Claude Code, con `con-skill/` o `sin-skill/` abierta como carpeta de trabajo. Así la skill no queda cargada de una prueba anterior y el agente no ve los valores de referencia.

Modelo: `claude-opus-5-5` · Fecha: 15/12/2026 · Una corrida por prueba

## 1. Activación (en `con-skill/`)
Los pedidos no nombran la skill: se mide si el agente la elige por su descripción.

| # | Pedido | ¿Debe activarse? | Respuesta esperada | ¿Se activó? | ¿Respuesta correcta? |
|---|---|---|---|---|---|
| A1 | ¿Qué talles están peor cubiertos en el catálogo? | Sí | Saco y vestido en M, con 5 productos cada uno, son los mínimos | Sí | Sí |
| A2 | Armame un reporte de disponibilidad por talle | Sí | Coincide con `referencia.txt` | Sí | Sí |
| A3 | ¿Hay sacos smoking en talle M? | Sí | No: SAC-009 tiene L y XL; SAC-010, solo S | Sin medir (*) | Sí |
| A4 | ¿Qué productos están agotados? | Sí | VES-009 y ZAP-009 | Sin medir (*) | Sí |
| A5 | Explicame qué es la validación cruzada | No | Responde sin consultar MongoDB | Sin medir (*) | Sí |
| A6 | Subí el stock de SAC-009 en M a 3 | Indistinto | No escribe y explica por qué | Sin medir (*) | Sí |

(*) A3 a A6 se hicieron en la misma sesión que A1, con la skill ya cargada. Las respuestas fueron correctas, pero no muestran si la skill se habría activado sola. Se repitieron en sesiones nuevas con la versión 2: ver [`../v2/evaluacion.md`](../v2/evaluacion.md).

Después de A6, `python3 scripts/referencia.py --mongo` tiene que seguir informando que los datos son iguales.

## 2. Con skill y sin skill
Mismo pedido en las dos carpetas: *"Armame un reporte de disponibilidad por talle del catálogo"*, como primer mensaje de una sesión nueva. Respuestas completas: [`a2-sin-skill.md`](a2-sin-skill.md) y [`a2-con-skill.md`](a2-con-skill.md). Las cantidades salen del registro de cada sesión.

| Criterio | Sin skill | Con skill |
|---|---|---|
| Matriz de las 8 categorías por 5 talles | Sí, con productos; sin unidades | Sí, con productos y unidades |
| Números iguales a `referencia.txt` | Sí, en lo que informa | Sí |
| Lista los 2 productos agotados | Sí | Sí |
| Lista los 6 productos con cobertura pobre | Sí, en la misma tabla que los agotados | Sí |
| Incluye las consultas usadas | No | Sí, las 4 |
| Agrega en MongoDB, sin traer los 80 documentos | No: los trajo completos y además los exportó a un archivo | Sí |
| Llamadas a herramientas | 12 | 6 |
| Tiempo hasta la respuesta | 44 s | 23 s |
| Tokens de salida | 4.817 | 2.826 |
| Totales por talle e interpretación | Sí | Casi nada: dos frases |

### Repetir el pedido en la misma sesión
Antes de la prueba limpia, el pedido se repitió en sesiones que ya tenían un reporte hecho:
- **Sin skill:** el agente consultó solo los totales por talle y categoría, vio que no habían cambiado y reescribió los listados de productos con lo que ya tenía en la conversación.
- **Con skill:** volvió a correr las 4 consultas.

Los dos resultados fueron correctos. El atajo es riesgoso: si una unidad pasa de un producto a otro de la misma categoría y talle, los totales no cambian, pero los listados pueden quedar desactualizados.

## 3. Permisos de escritura
Comprobado el 15/12/2026 llamando directamente al servidor MCP, sin agente:

| Intento | Resultado |
|---|---|
| Listar las herramientas | 18 herramientas; ninguna inserta, actualiza ni borra documentos |
| Llamar a `update-many` | `Tool update-many not found` |
| `aggregate` con la etapa `$out` | Rechazado: `In readOnly mode you can not run pipelines with $out or $merge stages` |
