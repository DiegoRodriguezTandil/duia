# Disponibilidad por talle: catálogo `outfits_tp.productos`

Datos del 15/12/2026: 80 productos, 8 categorías de 10 productos cada una, y 749 unidades. Un talle cuenta como disponible si tiene al menos 1 unidad.

**El 78% de las combinaciones producto-talle tiene stock (311 de 400), pero solo 27 de los 80 productos tienen los cinco talles.** M y L son los talles que faltan en más productos, aunque son los que más unidades suman: el stock está concentrado en algunos productos.

## Por talle

| Talle | Productos con stock | Sin stock | Con 1 sola unidad | Unidades |
|---|---|---|---|---|
| XS | 64 (80%) | 16 | 30 | 101 |
| S | 63 (79%) | 17 | 14 | 153 |
| M | 60 (75%) | 20 | 7 | 218 |
| L | 60 (75%) | 20 | 13 | 175 |
| XL | 64 (80%) | 16 | 29 | 102 |

XS y XL son los más frágiles: casi la mitad de los productos que los tienen están en la última unidad.

## Por categoría
Productos con stock en cada talle, sobre 10:

| Categoría | XS | S | M | L | XL | Cobertura | Con los 5 talles |
|---|---|---|---|---|---|---|---|
| Blusa | 10 | 9 | 9 | 9 | 8 | 90% | 5 |
| Corbata | 9 | 9 | 9 | 6 | 10 | 86% | 6 |
| Falda | 9 | 9 | 9 | 7 | 8 | 84% | 3 |
| Pantalón | 8 | 8 | 8 | 7 | 8 | 78% | 3 |
| Camisa | 8 | 6 | 8 | 8 | 8 | 76% | 2 |
| Zapatos | 7 | 8 | 7 | 8 | 7 | 74% | 4 |
| Saco | 7 | 6 | **5** | 8 | 8 | 68% | 1 |
| Vestido | 6 | 8 | **5** | 7 | 7 | 66% | 3 |

El faltante más marcado es el **M en sacos y vestidos**: no hay en la mitad de los productos.

## Productos más críticos
Les faltan tres talles o más:

| Código | Producto | Precio | Talles con stock (unidades) |
|---|---|---|---|
| VES-009 | Vestido de gala rojo de seda | $420.000 | **Agotado** |
| ZAP-009 | Zapatos de charol negros | $160.000 | **Agotado** |
| SAC-010 | Smoking azul medianoche | $365.000 | S (1) |
| SAC-009 | Smoking negro con solapa de raso | $340.000 | L (1), XL (2) |
| VES-007 | Vestido largo de satén verde esmeralda | $185.000 | XS (1), L (2) |
| ZAP-006 | Sandalias de taco medio nude | $89.000 | XS (1), S (2) |
| CAM-005 | Camisa de vestir blanca | $62.000 | M (5), XL (2) |
| COR-008 | Corbata fina plateada | $39.000 | XS (1), XL (1) |

Casi todos son de vestir o de gala. Otros 15 productos tienen dos talles sin stock y 30 tienen uno solo.

## Para tener en cuenta
- **Corbatas y zapatos:** están cargados con talles XS a XL, algo raro para esas categorías. Puede ser un error de carga o una simplificación. Sin ellas, la cobertura general casi no cambia (77%).
- **Prioridades de reposición:** la base no tiene ventas, así que el reporte muestra qué falta, pero no qué conviene reponer primero.

Si te sirve, lo paso a Excel con el detalle de los 80 productos.
