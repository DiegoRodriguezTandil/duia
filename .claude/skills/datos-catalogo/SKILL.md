---
name: datos-catalogo
description: Agregar o modificar datos de Hilván (productos, stock, precios, guías de estilo) manteniendo coherentes Chroma y MongoDB. Usar al sumar prendas, guías o eventos.
---
# Datos del catálogo y guías

Los datos son **sintéticos** (tienda ficticia). Fuente única: `data/productos.json` y `data/guias/*.md`.

## Producto (`productos.json`)
```json
{ "id": "SAC-011", "nombre": "…", "categoria": "saco", "descripcion": "1–2 frases semánticas",
  "metadata": {"color": "azul noche", "color_hex": "#1F2A44", "formalidad": 4, "temporada": "verano|invierno|media estación|todo el año",
               "material": "lino", "ocasiones": ["casamiento_noche"]},
  "precio": 199900, "stock": {"XS":0,"S":1,"M":3,"L":2,"XL":0} }
```
- `id` único `ABC-123` (SAC, CAM, PAN, VES, FAL, BLU, ZAP, COR). El mismo id en Chroma y Mongo.
- `categoria` ∈ `CATEGORIAS` (`contrato.py`). `formalidad` 1–5. Talles `XS…XL` (todos presentes, 0 si no hay).
- La **descripción** es lo que se indexa: incluir color, tela, ocasión, temporada y con qué combina. No poner precio ni talle.
- Para ejercitar casos: variar stock por talle y precio (agotados, caros, baratos), y formalidad.

## Guía (`guias/<evento>.md`)
```
---
evento: casamiento_noche
formalidad_min: 4
---
# Título
## Sección (un chunk por "##")
texto…
```
`formalidad_min` es la formalidad mínima del evento. `evento: general` no la define.

## Procedimiento
1. Editar los archivos (mantener consistencia: un nuevo evento necesita su guía; una nueva categoría necesita cambios en `contrato.py`, `Swatch.tsx`, `format.ts`).
2. Validar JSON: `python -c "import json;json.load(open('data/productos.json'))"` y ids únicos.
3. `make seed` (re-indexa Chroma y hace upsert en Mongo; borra de Mongo lo que ya no esté).
4. `make umbral` y `make eval`: agregar a `scripts/calibrar_umbral.py` etiquetas si hay nuevos productos relevantes.
5. Documentar el cambio de corpus en `INFORME.md §Datos`.

## Cuidado
- Un producto sin guía/evento asociado igual se recupera por semántica; la formalidad lo filtra.
- Si se borra un producto, revisar `calibrar_umbral.py` y `casos.json` (ids esperados).
