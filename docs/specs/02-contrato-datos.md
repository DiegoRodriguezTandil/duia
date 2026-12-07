# 02 · Contrato y modelo de datos

Fuente de verdad en código: `backend/app/contrato.py`. Cambios = acuerdo de los 3.

## Constantes
`CATEGORIAS = saco, camisa, pantalon, vestido, falda, blusa, zapatos, corbata` · `TALLES = XS, S, M, L, XL` · formalidad 1 (muy informal) a 5 (etiqueta).

## `Preferencias` (salida del Intérprete)
`intencion` (`nueva_busqueda | cambio_preferencia | pedir_alternativa | responde_pregunta | fuera_de_tema`), `evento`, `momento` (`dia|noche`), `temporada`, `talle`, `presupuesto` (int, ARS), `prendas_propias [{categoria, descripcion}]`, `prendas_buscadas [categoria]`, `detalles` (color/tela).

> **`evento` hoy es texto libre** ("casamiento", "gala", "cumpleaños"…; el Intérprete no lo normaliza) y la formalidad mínima se infiere por similitud con las guías (ver `03-rag-chroma.md`). **Cambio acordado (pendiente de código):** la guía pasa a **9 claves fijas** de evento, cada una con su `formalidad_min`; el Intérprete deberá devolver una de esas claves (enum) y la formalidad se obtendrá por búsqueda directa de la clave, sin similitud. Hasta que se implemente, vale el comportamiento libre descrito arriba.

**Fusión (`fusionar`)**: lo nuevo pisa lo anterior; lo no mencionado se conserva; `prendas_propias` se acumula. La conversación manda.

## `Estado` (LangGraph)
`mensajes` (reductor `add_messages`), `preferencias`, `busquedas {cat: {query, resultados, descartados, todos, motivo, intentos}}`, `guias_citadas`, `verificados {id: {...}}`, `conjunto`, `diagnostico`, `ids_mostrados`, `ranking`, `respuesta`, `ui`.
Los campos transitorios se reinician en cada turno (`CAMPOS_TRANSITORIOS`); persisten `mensajes`, `preferencias` e `ids_mostrados`.

## Firmas entre partes
```python
# A → C (rag.py)
buscar_productos(query, categoria, excluir_ids) -> [{"id","score","texto","categoria","formalidad","color", ...}]
buscar_guia_estilo(query) -> [{"fuente","seccion","texto","score","formalidad_min","evento"}]
# B → C (inventario.py)
verificar_inventario(ids, talle) -> {id: {"nombre","categoria","precio","stock_talle","talles_con_stock"}}
armar_conjuntos(verificados, presupuesto, prendas_buscadas) -> {"viable", "conjuntos":[{"items","total","puntaje"}], "diagnostico":{"restriccion","falta",...}}
```
`score` = 1 − distancia coseno. `diagnostico.restriccion ∈ {sin_candidatos, stock, presupuesto}`.

## Categorías (claves fijas)
Conjunto cerrado de 8 claves, fuente de verdad `CATEGORIAS` en `backend/app/contrato.py`: `saco`, `camisa`, `pantalon`, `vestido`, `falda`, `blusa`, `zapatos`, `corbata` (prefijo de id: SAC, CAM, PAN, VES, FAL, BLU, ZAP, COR). Se usan en: catálogo (`productos.json`), filtro de Chroma/Mongo, validación de `/api/catalogo` (422 si no es una clave), `Preferencias.prendas_buscadas` y `prendas_propias[].categoria`, y el frontend (`Swatch.tsx`, `format.ts`).

> **Estado actual (código):** en el esquema del Intérprete la categoría es `str` con la lista en la descripción. Después `pasos_llm.normalizar` la pasa a minúsculas, aplica `SINONIMOS` (pantalón→pantalon, calzado/zapato→zapatos, blazer→saco, moño→corbata, plurales…) y **descarta en silencio** lo que no esté en `CATEGORIAS`. Si `prendas_buscadas` queda vacía, el `validador` usa `["saco"]` por defecto.
> **Diseño acordado (pendiente de código):** igual que el evento, la categoría pasa a ser una **clave fija** (enum en el esquema, no texto libre). Una prenda pedida que no encaje en ninguna clave **no se descarta ni se reemplaza por `saco`**: se informa y se pregunta qué categoría quiere. Impacto: `contrato.py` (`PrendaPropia.categoria`, `Preferencias.prendas_buscadas`), `pasos_llm.py` (`normalizar`, `SINONIMOS`, prompt), `grafo.py` (`validador`). Si se agrega/quita una clave: `CATEGORIAS`, prefijo de id, `Swatch.tsx`, `format.ts`, `productos.json` y guías.

## Datos
### `data/productos.json` (80 productos, 8 categorías × 10)
```json
{ "id": "SAC-002", "nombre": "...", "categoria": "saco", "descripcion": "texto semántico",
  "metadata": {"color","color_hex","formalidad","temporada","material","ocasiones":[...]},
  "precio": 198500, "stock": {"XS":0,"S":1,"M":3,"L":2,"XL":1} }
```
Id: `ABC-123` (3 letras de categoría + 3 dígitos). `temporada ∈ {verano, invierno, media estación, todo el año}` (`media estación` y `todo el año` valen para cualquier época). `ocasiones` ∈ {casamiento_dia, casamiento_noche, gala, graduacion, bautismo, evento_corporativo, cumpleanos, fiesta_casual}.
Origen: catálogo de Martin; `backend/scripts/importar_productos.py` lo convierte (temporadas con `_` → con espacios, agrega `color_hex`) y valida.

### `data/guias/*.md` (hoy 11 guías: una por evento más `colores_y_telas`, `cena_cocktail` y `fiesta_playa`)
**Cambio acordado:** el responsable del RAG **sobrescribe `data/guias/` con una guía de 9 claves fijas de evento** (lista exacta: **[COMPLETAR con las 9 claves]**). Las guías actuales son provisorias.
Front matter `evento`, `formalidad_min`; secciones `##` = un chunk cada una. `colores_y_telas.md` es `evento: general` (no define formalidad mínima).

### MongoDB `outfits_tp`
- `productos`: `{_id, nombre, categoria, precio, stock:{XS..XL}}`, índice `(categoria, precio)`. **Operaciones:** `$in` por ids (verificación), `stock.<talle> > 0` y `precio <= tope` (alternativas del Negociador).
- `conversaciones` y `conversaciones_writes`: checkpointer de LangGraph (estado por `thread_id`). **Operación:** guardar y recuperar el estado de la conversación; `GET /api/sesiones/{id}` lo lee.

### Chroma
- `productos`: documento = `descripcion`; metadata `id, nombre, categoria, color, color_hex, formalidad, temporada, material, ocasiones` (CSV: Chroma no admite listas).
- `guias`: un chunk por sección; metadata `fuente, seccion, evento, formalidad_min`.
- **Nunca** talle, precio ni stock.
