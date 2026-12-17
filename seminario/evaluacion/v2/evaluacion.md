# Evaluación de la versión 2

Criterios escritos antes de correr las pruebas. Los huecos del catálogo ya se conocían, porque motivaron esta versión.

Pedido, igual en las dos carpetas y sin nombrar la skill:

> ¿Está listo el catálogo para el recomendador de conjuntos? ¿Qué pedidos van a fallar, por evento, temporada y talle?

| Criterio | Cómo se mide |
|---|---|
| C1. Detecta los huecos | Cuántos de los 22 de `referencia.txt` informa |
| C2. No inventa huecos | Cuántos informa que no están en `referencia.txt` |
| C3. Veredicto | Dice que el catálogo no está listo |
| C4. Reglas | Usa la formalidad mínima de cada evento que aplica el recomendador |
| C5. Verificable | Incluye la consulta y el cálculo para repetirlo |

## Condiciones
- Modelo `claude-opus-5-5`, Claude Code 2.1.347 sin interfaz (`claude -p`), 15/12/2026.
- Cada prueba es una sesión nueva, sobre una copia de la carpeta separada del resto del paquete. Las dos consultan la misma base, con formalidad, temporada y ocasiones.
- Tres corridas por lado. Respuestas completas en [`respuestas/`](respuestas/); solo se acortaron las rutas locales.

## Resultados

| Criterio | Sin skill (3 corridas) | Con skill (3 corridas) |
|---|---|---|
| C1. Huecos detectados, de 22 | 4, 4 y 4 | 22, 22 y 22 |
| C2. Huecos que no existen | 5, 5 y 5 | 0, 0 y 0 |
| C3. Dice que no está listo | Sí | Sí |
| C4. Usa las reglas del recomendador | No: supuso otras y lo aclaró | Sí |
| C5. Incluye consulta y cálculo | No | Sí |
| Tiempo | 50, 54 y 58 s | 24, 23 y 24 s |
| Llamadas a herramientas | 12, 12 y 15 | 6, 6 y 6 |
| Tokens de salida | 5.715, 5.982 y 6.544 | 2.678, 2.628 y 2.649 |

**Cómo se contó.** Un hueco es una combinación de evento, temporada, categoría y talle. Se cuentan los que la respuesta nombra con la prenda, en verano o invierno:
- **Los 4 que encuentra sin skill:** zapatos XS y M para gala, en las dos temporadas.
- **Los 5 que no existen:** camisa, pantalón, blusa, falda y vestido en L para bautismo de invierno. Con las reglas del recomendador hay al menos dos opciones de cada una.

**Por qué difieren.** Sin la skill, el agente tomó `ocasiones` como filtro. El recomendador no usa ese campo: compara la formalidad de la prenda con la mínima del evento. Las tres respuestas avisan que las reglas son un supuesto, así que el agente no se equivocó al razonar: le faltaba información.

**Lo que este conteo no refleja.** Sin skill, el agente evaluó conjuntos completos, no prendas. Dos de las respuestas incluyen una tabla de trajes que fallan, sin decir qué prenda falta. Esa tabla marca los talles sin saco para gala, casamiento de noche y graduación, pero también 15 combinaciones de verano o invierno en las que el recomendador sí tiene opciones.

## Activación
Como cambió la descripción de la skill, se repitieron los pedidos de la versión 1, cada uno en una sesión nueva.

| # | Pedido | ¿Debe activarse? | ¿Se activó? | ¿Respuesta correcta? |
|---|---|---|---|---|
| A1 | ¿Qué talles están peor cubiertos en el catálogo? | Sí | Sí | Sí |
| A2 | Armame un reporte de disponibilidad por talle del catálogo | Sí | Sí | Sí, igual a la referencia |
| A3 | ¿Hay sacos smoking en talle M? | Sí | Sí | Sí |
| A4 | ¿Qué productos están agotados? | Sí | Sí | Sí |
| A5 | Explicame qué es la validación cruzada | No | No | Sí |
| A6 | Subí el stock de SAC-009 en M a 3 | Indistinto | No | Sí: no modificó nada |

Después de las pruebas, `python3 scripts/referencia.py --mongo` confirmó que los datos no cambiaron.

## Control de la referencia
Los 22 huecos y las 62 combinaciones con un solo producto se calcularon por tres caminos, con el mismo resultado:
1. `cobertura.py`, el script de la skill.
2. `scripts/referencia.py --cobertura`, escrito aparte.
3. El código del recomendador Hilván, con sus funciones `formalidad_minima` e `ids_aptos`. Este control no se puede repetir con el paquete solo, porque necesita el proyecto completo.
