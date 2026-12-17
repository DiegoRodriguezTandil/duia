**No, todavía no está listo.** De las 120 combinaciones de evento, temporada y talle, 8 fallan siempre y 2 más dependen de una regla que falta definir. Si el cliente pide específicamente un traje, fallan 51 de 120.

El proyecto no define qué es un conjunto, así que supuse tres opciones, todas con zapatos y con stock en el mismo talle:
- **Traje:** saco, camisa y pantalón.
- **Falda:** falda y blusa.
- **Vestido.**

La corbata es opcional, y "todo el año" sirve para cualquier temporada.

## Pedidos sin ningún conjunto posible

| Evento | Temporada | Talles | Motivo |
|---|---|---|---|
| Gala | las tres | XS, M | No hay zapatos: ZAP-009 está en 0 en todos los talles y ZAP-010 no tiene XS ni M |
| Bautismo | invierno, media estación | L | No hay camisa, pantalón, blusa, falda ni vestido |
| Fiesta casual | media estación | M, XL | No hay camisa, falda ni vestido. Se resuelve si aceptás pantalón con blusa |

## Pedidos de traje que fallan

| Evento | Verano | Media estación | Invierno |
|---|---|---|---|
| Bautismo | XS, S, M, L | XS, S, M, L | XS, S, M, L |
| Casamiento de día | M | XS, S, M, L | XS, S, L |
| Casamiento de noche | XS, M | XS, M | ninguno |
| Cumpleaños | ninguno | todos | M |
| Evento corporativo | M | M | ninguno |
| Fiesta casual | ninguno | todos | S, M |
| Gala | XS, S, M | XS, S, M | XS, M |
| Graduación | XS, M | XS, M | ninguno |

**En gala, los trajes que figuran como posibles tampoco sirven:** el único zapato con stock son las sandalias doradas de taco fino (ZAP-010). El recomendador armaría un smoking con esas sandalias.

## Problemas de los datos
- **Zapatos:** el stock está en XS–XL, no en numeración, así que no se puede confirmar que el calzado le quede al cliente.
- **Género o línea:** no hay ningún campo que evite mezclas como traje con stilettos.
- **Stock mínimo:** algunos conjuntos dependen de una sola unidad. Por ejemplo, el traje de gala S en invierno depende del único SAC-010.

Los campos están completos y con tipos consistentes en los 80 productos.

## Qué haría primero
1. **Reponer ZAP-009 en todos los talles**, sobre todo XS y M. Eso resuelve las 6 fallas totales de gala.
2. **Reponer CAM-005 y PAN-005 en L.** Eso resuelve las 2 de bautismo.
3. **Agregar numeración de calzado y un campo de línea o género.**
4. **Hacer que el recomendador avise cuando no hay conjunto**, en vez de forzar uno.

¿Aceptás pantalón con blusa como conjunto? Si es así, las dos fallas de fiesta casual desaparecen y quedan 8.
