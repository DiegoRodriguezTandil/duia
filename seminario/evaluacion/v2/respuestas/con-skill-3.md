Ya exporté el catálogo y calculé la cobertura; este es el resultado.

## Validación del catálogo — 2026-12-15
**Veredicto: no apto.** 22 huecos y 62 combinaciones sin alternativa, sobre 640 (80 productos).

### Qué pedidos van a fallar
Fallan los pedidos que necesiten alguna de estas prendas en ese talle:

| evento | temporada | prendas y talles sin ningún producto |
|---|---|---|
| gala | verano | saco XS, S, M; vestido XS, S, M, L, XL; blusa XL; zapatos XS, M |
| gala | invierno | saco XS, M; vestido L; blusa XL; zapatos XS, M |
| casamiento_noche | verano | saco XS, M |
| graduacion | verano | saco XS, M |
| bautismo | verano | saco M |

### Dónde no hay alternativa
Hay un solo producto: si se agota, o no encaja en presupuesto o estilo, también falla.

| evento | temporada | prendas y talles con un solo producto |
|---|---|---|
| gala | verano | saco L, XL; camisa XS, S, XL; pantalon S, M, L, XL; falda XS, S, M, L, XL; zapatos S, L, XL; corbata XS, S, M, L, XL |
| gala | invierno | saco S, L, XL; camisa XS, S, XL; pantalon S, M, L, XL; vestido XS, S, M, XL; zapatos S, L, XL |
| casamiento_noche | verano | saco S; vestido S, M, XL; falda XL; blusa XL; zapatos XS |
| casamiento_noche | invierno | saco XS, M; zapatos XS |
| graduacion | verano | saco S; vestido S, M, XL; falda XL; blusa XL; zapatos XS |
| graduacion | invierno | saco XS, M; zapatos XS |
| bautismo | verano | saco XS |
| casamiento_dia | verano | saco M |
| evento_corporativo | verano | saco M |

### Qué significa
- **Gala es lo más grave.** En verano no hay vestido en ningún talle, y en ambas temporadas faltan zapatos XS y M, así que en esos talles no se puede armar un conjunto que incluya calzado.
- **El saco es el problema que más se repite.** Quien use XS o M se queda sin saco en gala (ambas temporadas) y en casamiento de noche y graduación de verano. En bautismo de verano solo falta el M.
- **Qué corregir primero:** zapatos de gala XS y M, vestidos de gala de verano en todos los talles, y sacos formales XS y M aptos para verano. Un saco de formalidad 5, de verano o de temporada neutra, sirve también para los eventos menos formales.
- **Sin huecos ni riesgos:** cumpleaños y fiesta casual todo el año, y bautismo, casamiento de día y evento corporativo en invierno.

Es un **mejor caso**: no considera presupuesto, color ni estilo, así que pueden fallar más pedidos. Tampoco incluye el evento `otro`, que no tiene formalidad mínima. El cálculo es por prenda y no verifica qué prendas exige cada conjunto: un hueco de saco, por ejemplo, no afecta a un conjunto con vestido.

### Cómo se calculó
- **Consulta:** `export` de `outfits_tp.productos` con `find` y filtro `{}`, formato `relaxed`.
- **Comando:** `python3 .claude/skills/disponibilidad-talles/scripts/cobertura.py <archivo exportado>`
- **Reglas** (`references/reglas.json`): el producto cuenta si tiene stock en el talle, es de la temporada del evento o neutra (`todo el año`, `media estación`) y alcanza la formalidad mínima:
  - gala: 5
  - casamiento_noche y graduacion: 4
  - bautismo: 3
  - casamiento_dia y evento_corporativo: 2
  - cumpleanos y fiesta_casual: 1
