## Validación del catálogo: 2026-12-15
**Veredicto: no apto.** 22 huecos y 62 combinaciones sin alternativa, sobre 640.

Los huecos están en gala, casamiento de noche, graduación y bautismo. Bautismo de invierno, casamiento de día y evento corporativo de invierno, cumpleaños y fiesta casual están cubiertos.

### Qué pedidos van a fallar
Fallan los pedidos que necesiten alguna de estas prendas en ese talle:

| evento | temporada | prendas y talles sin ningún producto |
|---|---|---|
| gala | verano | saco XS, S, M; vestido en todos los talles; blusa XL; zapatos XS, M |
| gala | invierno | saco XS, M; vestido L; blusa XL; zapatos XS, M |
| casamiento de noche | verano | saco XS, M |
| graduación | verano | saco XS, M |
| bautismo | verano | saco M |

### Dónde no hay alternativa
Hay un solo producto; si se agota o no entra en el presupuesto, el pedido también falla.

| evento | temporada | prendas y talles con un solo producto |
|---|---|---|
| gala | verano | saco L, XL; camisa XS, S, XL; pantalón S, M, L, XL; falda y corbata en todos los talles; zapatos S, L, XL |
| gala | invierno | saco S, L, XL; camisa XS, S, XL; pantalón S, M, L, XL; vestido XS, S, M, XL; zapatos S, L, XL |
| casamiento de noche y graduación | verano | saco S; vestido S, M, XL; falda XL; blusa XL; zapatos XS |
| casamiento de noche y graduación | invierno | saco XS, M; zapatos XS |
| bautismo | verano | saco XS |
| casamiento de día y evento corporativo | verano | saco M |

### Qué significa
- **Más afectados:** quienes usan XS o M. Para gala no tienen saco ni zapatos en ninguna temporada, así que no se les puede armar un conjunto con calzado.
- **Gala de verano:** nadie puede recibir un vestido, y en XL tampoco hay blusa para combinar con falda.
- **Qué corregir primero:** sacos M y XS de formalidad 5 y temporada neutra ("todo el año" o "media estación"). Cierran los huecos de saco en esos talles en todos los eventos.
- **Después:** zapatos XS y M, vestidos para gala, blusa XL y saco S para gala de verano, también de formalidad 5.

Este es el **mejor caso**: no considera presupuesto, color ni estilo, así que en la práctica pueden fallar más pedidos. Tampoco incluye el evento `otro`, que no tiene formalidad mínima.

### Cómo se calculó
- **Datos:** `count` (80 productos) y `export` de `outfits_tp.productos`, con `find`, filtro `{}` y formato `relaxed`. Solo lectura.
- **Comando:** `python3 ".claude/skills/disponibilidad-talles/scripts/cobertura.py" "~/.mongodb/mongodb-mcp/exports/6b21addd28d7109b76ad01b0/6b21ade328d7109b76ad01b1.json"` (el archivo exportado vence a los pocos minutos).
- **Reglas** (`references/reglas.json`): el producto debe tener stock en el talle, ser de la temporada del evento o neutra, y alcanzar la formalidad mínima:
  - gala: 5
  - casamiento de noche y graduación: 4
  - bautismo: 3
  - casamiento de día y evento corporativo: 2
  - cumpleaños y fiesta casual: 1
