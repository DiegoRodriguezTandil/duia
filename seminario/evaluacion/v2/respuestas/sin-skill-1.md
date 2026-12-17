**Todavía no del todo.** Los 80 productos tienen los metadatos completos, pero 8 de las 120 combinaciones de evento, temporada y talle no pueden armar ningún conjunto. Son todas de gala o bautismo, y el problema es el stock.

En la carpeta no hay código ni reglas del recomendador, así que **supuse** que un conjunto es uno de estos:
- **Traje:** saco, camisa, pantalón y zapatos (corbata opcional).
- **Vestido:** vestido y zapatos.
- **Blusa:** blusa, falda o pantalón, y zapatos.

Todas las prendas deben tener stock en el talle pedido y servir para el evento y la temporada. "Todo el año" vale para cualquier temporada.

## Pedidos que fallan siempre

| Evento | Temporada | Talles | Qué falta |
|---|---|---|---|
| Gala | verano, media estación, invierno | XS y M | Zapatos: `ZAP-009` está en 0 en todos los talles y `ZAP-010` no tiene XS ni M |
| Bautismo | media estación, invierno | L | Camisa, pantalón, blusa, falda y vestido |

Bautismo L en verano funciona, pero depende de una sola unidad de `VES-005`.

## Pedidos que fallan si la persona quiere traje
Son 51 de 120, incluidos los 8 anteriores:

| Evento | Verano | Media estación | Invierno |
|---|---|---|---|
| Bautismo | XS, S, M, L | XS, S, M, L | XS, S, M, L |
| Gala | XS, S, M | XS, S, M | XS, M |
| Casamiento de día | M | XS, S, M, L | XS, S, L |
| Fiesta casual | – | todos | S, M |
| Cumpleaños | – | todos | M |
| Casamiento de noche | XS, M | XS, M | – |
| Graduación | XS, M | XS, M | – |
| Evento corporativo | M | M | – |

Sin traje (vestido o blusa), fallan 10: los 8 de la primera tabla y gala XL en verano y media estación.

## Qué reponer primero
1. **`ZAP-010` (o `ZAP-009`) en XS y M:** resuelve los 6 fallos de gala, con blusa y falda o pantalón.
2. **`CAM-005` y `PAN-005` en L:** resuelven los 2 de bautismo, con traje.

## Para definir antes de lanzar
- **Talles de zapatos:** están cargados de XS a XL, no por número. Aunque el sistema encuentre un conjunto, no garantiza que el calzado le quede a la persona.
- **Talles de corbatas:** también van de XS a XL. Conviene ignorar el talle en esa categoría.
- **Traje o vestido:** el catálogo no indica para quién es cada prenda, así que el recomendador tiene que preguntar la preferencia.
- **Sin resultados:** hace falta una respuesta prevista, como ofrecer otro talle u otro tipo de conjunto.

¿Tus reglas coinciden con estos tres tipos de conjunto? Si la corbata es obligatoria o hay otras combinaciones, los números cambian y los recalculo.
