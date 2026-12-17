**No está listo del todo.** De las 120 combinaciones posibles (8 eventos × 3 temporadas × 5 talles), **8 no tienen ningún conjunto posible** y otras 10 tienen solo 1 o 2. Los 80 productos están bien cargados: no faltan precios, colores ni talles. El problema es el stock.

No encontré las reglas del recomendador en la carpeta, así que supuse esto:
- Un conjunto es zapatos + vestido, o zapatos + blusa/camisa + pantalón/falda.
- Todas las prendas van en el mismo talle, con stock y marcadas para ese evento.
- "Todo el año" sirve para cualquier temporada.

## Pedidos que fallan

| Evento | Temporada | Talle | Motivo |
|---|---|---|---|
| Gala | las tres | XS y M | No hay zapatos: los de charol (ZAP-009) tienen stock 0 y las sandalias doradas (ZAP-010) no tienen esos talles |
| Bautismo | invierno y media estación | L | No hay blusa, camisa, pantalón, falda ni vestido |

## Pedidos al límite

| Evento | Temporada | Talle | Conjuntos posibles |
|---|---|---|---|
| Bautismo | verano | L | 1 |
| Casamiento de día | invierno | L | 1 |
| Casamiento de día | media estación | L | 2 |
| Casamiento de día | invierno | XS | 2 |
| Bautismo | invierno y media estación | XS y S | 2 |
| Gala | verano y media estación | XL | 2 |

## Si el recomendador tiene que armar trajes
Si exige camisa + pantalón + saco + zapatos, fallan **51 de 120**. Los huecos más grandes:
- **Bautismo:** solo funciona en XL.
- **Cumpleaños y fiesta casual en media estación:** fallan en todos los talles.
- **Talle M:** en verano y media estación solo funciona para cumpleaños y fiesta casual de verano.

## Qué corregir
1. **Reponer ZAP-009 en XS y M.** Resuelve los 6 fallos de gala.
2. **Reponer en L una parte de arriba y una de abajo para bautismo**, por ejemplo BLU-005 o CAM-005, y PAN-005 o FAL-005. Resuelve los otros 2.
3. **Agregar género o estilo a los productos.** Hoy ese dato no existe. En gala, los únicos zapatos con stock son sandalias de taco, así que el recomendador las combinaría con un smoking.
4. **Revisar los talles de zapatos.** Están cargados de XS a XL, no por número. Si el cliente pide un 39, hace falta una conversión.

¿Qué reglas usa el recomendador: el saco es obligatorio y puede mezclar talles? Con eso ajusto la lista, porque el total de fallos cambia mucho (8 o 51).
