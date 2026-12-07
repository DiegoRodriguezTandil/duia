# 02 · Contrato y modelo de datos

Fuente de verdad en código: `backend/app/contrato.py`. Cambios = acuerdo de los 3.

## Constantes
`CATEGORIAS = saco, camisa, pantalon, vestido, falda, blusa, zapatos, corbata` · `TALLES = XS, S, M, L, XL` · formalidad 1 (muy informal) a 5 (etiqueta).

## `Preferencias` (salida del Intérprete)
`intencion` (`nueva_busqueda | cambio_preferencia | pedir_alternativa | responde_pregunta | fuera_de_tema`), `evento`, `momento` (`dia|noche`), `temporada`, `talle`, `presupuesto` (int, ARS), `prendas_propias [{categoria, descripcion}]`, `prendas_buscadas [categoria]`, `detalles` (color/tela).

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

## Datos
### `data/productos.json` (37 productos, 8 categorías)
```json
{ "id": "SAC-002", "nombre": "...", "categoria": "saco", "descripcion": "texto semántico",
  "metadata": {"color","color_hex","formalidad","temporada","material","ocasiones":[...]},
  "precio": 198500, "stock": {"XS":0,"S":1,"M":3,"L":2,"XL":1} }
```
Id: `ABC-123` (3 letras de categoría + 3 dígitos). `temporada ∈ {verano, invierno, todo el año}`.

### `data/guias/*.md` (7 guías)
Front matter `evento`, `formalidad_min`; secciones `##` = un chunk cada una. `colores_y_telas.md` es `evento: general` (no define formalidad mínima).

### MongoDB `outfits_tp`
- `productos`: `{_id, nombre, categoria, precio, stock:{XS..XL}}`, índice `(categoria, precio)`. **Operaciones:** `$in` por ids (verificación), `stock.<talle> > 0` y `precio <= tope` (alternativas del Negociador).
- `conversaciones` y `conversaciones_writes`: checkpointer de LangGraph (estado por `thread_id`). **Operación:** guardar y recuperar el estado de la conversación; `GET /api/sesiones/{id}` lo lee.

### Chroma
- `productos`: documento = `descripcion`; metadata `id, nombre, categoria, color, color_hex, formalidad, temporada, material, ocasiones` (CSV: Chroma no admite listas).
- `guias`: un chunk por sección; metadata `fuente, seccion, evento, formalidad_min`.
- **Nunca** talle, precio ni stock.
