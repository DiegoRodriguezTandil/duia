## Validación del catálogo: 2026-12-15
**Veredicto: no apto.** Hay 22 huecos y 62 combinaciones sin alternativa, sobre 640. Una combinación es evento × temporada × categoría × talle, y se revisaron 80 productos.

### Qué pedidos van a fallar
| evento | temporada | prendas y talles sin ningún producto |
|---|---|---|
| gala | verano | saco XS, S, M; vestido en todos los talles; blusa XL; zapatos XS, M |
| gala | invierno | saco XS, M; vestido L; blusa XL; zapatos XS, M |
| casamiento_noche | verano | saco XS, M |
| graduacion | verano | saco XS, M |
| bautismo | verano | saco M |

### Dónde no hay alternativa
En estos casos hay un solo producto: si se agota o no entra en el presupuesto, el pedido también falla.

| evento | temporada | prendas y talles con un solo producto |
|---|---|---|
| gala | verano | saco L, XL; camisa XS, S, XL; pantalon S, M, L, XL; falda y corbata en todos los talles; zapatos S, L, XL |
| gala | invierno | saco S, L, XL; camisa XS, S, XL; pantalon S, M, L, XL; vestido XS, S, M, XL; zapatos S, L, XL |
| casamiento_noche y graduacion | verano | saco S; vestido S, M, XL; falda XL; blusa XL; zapatos XS |
| casamiento_noche y graduacion | invierno | saco XS, M; zapatos XS |
| bautismo | verano | saco XS |
| casamiento_dia y evento_corporativo | verano | saco M |

Quedan **aptos** bautismo, casamiento_dia y evento_corporativo en invierno, y cumpleanos y fiesta_casual en ambas temporadas.

### Qué significa
- **Gala es el problema principal.** En talles XS y M no hay zapatos en ninguna temporada, así que no se puede armar un conjunto completo con calzado. En verano tampoco hay ningún vestido.
- **El saco formal en XS y M es la falla que más se repite.** Afecta a gala y, en verano, también a casamiento_noche y graduacion; en bautismo de verano falta solo el M.
- **Qué corregir primero:** sacos de formalidad 5 y temporada neutra en XS y M, porque sirven para todos esos eventos. Después, zapatos de gala en XS y M, y vestidos de gala de verano en todos los talles.
- **Un hueco no siempre bloquea el pedido entero.** Significa que falta esa prenda. Si el recomendador puede reemplazarla (por ejemplo, falda y blusa en lugar de vestido), el pedido podría salir igual; eso no lo comprobé.

Es un **mejor caso**: no considera presupuesto, color ni estilo, así que en la práctica pueden fallar más pedidos. Tampoco incluye el evento `otro`, que no tiene formalidad mínima.

### Cómo se calculó
- **Datos:** `export` del MCP de MongoDB sobre `outfits_tp.productos`, con `find` y `filter: {}`, en formato `relaxed`. Fue solo lectura.
- **Comando:** `python3 scripts/cobertura.py <archivo exportado>`
- **Reglas** (`references/reglas.json`): el producto cuenta si cumple la formalidad mínima del evento, es de esa temporada o neutra (`todo el año`, `media estación`) y tiene stock en el talle.
- **Formalidad mínima:** gala 5; casamiento_noche y graduacion 4; bautismo 3; casamiento_dia y evento_corporativo 2; cumpleanos y fiesta_casual 1.
