# 02 · Contrato y modelo de datos

Fuente de verdad en código: `backend/app/contrato.py`. Cambios = acuerdo de los 3.

## Constantes
`CATEGORIAS = saco, camisa, pantalon, vestido, falda, blusa, zapatos, corbata` · `TALLES = XS, S, M, L, XL` · formalidad 1 (muy informal) a 5 (etiqueta).

## `Preferencias` (salida del Intérprete)
`intencion` (`nueva_busqueda | cambio_preferencia | pedir_alternativa | responde_pregunta | fuera_de_tema`), `evento` (clave fija, ver *Eventos*), `momento` (`dia|noche`), `temporada`, `talle`, `presupuesto` (int, ARS), `prendas_propias [{categoria, descripcion}]`, `prendas_buscadas [categoria]` (vacía si no lo dice y no hay prendas propias de donde inferirla), `prendas_no_disponibles [str]` (lo pedido que no es una categoría), `detalles` (color/tela).

> `evento` ya **no es texto libre**: es una de las 9 claves fijas de la sección *Eventos* (el Intérprete devuelve la clave; `normalizar` convierte cualquier otro valor en `otro`).

**Fusión (`fusionar`)**: lo nuevo pisa lo anterior; lo no mencionado se conserva; `prendas_propias` se acumula; `prendas_no_disponibles` no se arrastra (es solo lo del último mensaje). La conversación manda. **Búsqueda nueva:** si el Intérprete clasifica `nueva_busqueda` (primer pedido o cambio a otro evento, aunque la persona diga "cambio"; corregir el horario de un casamiento no cuenta), se arranca de cero salvo `CAMPOS_DE_LA_PERSONA` (`talle`), para no arrastrar detalles, horario, prendas propias ni presupuesto del pedido anterior. Protección: si el turno anterior terminó en `faltan_datos`, el mensaje se toma como respuesta y no se borra nada, salvo que nombre un evento distinto.

## `Estado` (LangGraph)
`mensajes` (reductor `add_messages`), `preferencias`, `busquedas {cat: {query, resultados, descartados, todos, motivo, intentos}}`, `guias_citadas`, `verificados {id: {...}}`, `conjunto`, `diagnostico`, `ids_mostrados`, `ranking`, `respuesta`, `ui`.
Los campos transitorios se reinician en cada turno (`CAMPOS_TRANSITORIOS`); persisten `mensajes`, `preferencias` e `ids_mostrados`.

## Firmas entre partes
Declaradas (como documentación) en `backend/app/contrato.py`, con el detalle de cada clave. Verificadas contra el código y los datos reales.
```python
# A → C
rag.buscar_productos(query, categoria, excluir_ids=None) -> [{"id","nombre","score","texto","categoria","formalidad","color","color_hex","material","temporada","ocasiones"}]
rag.buscar_guia_estilo(query, evento=None) -> [{"fuente","seccion","texto","score","formalidad_min","evento"}]   # con `evento`: filtro exacto por clave
rag.formalidad_por_evento() -> {evento: formalidad_min}   # lee el front matter de data/guias (cacheado)
relevancia.formalidad_minima(evento) -> int | None
relevancia.evaluar_categoria(categoria, query, prefs, formalidad_min, guias, excluir_ids, candidatos_iniciales=None)
    -> {"query","resultados","motivo","intentos","descartados":[{"id","motivo"}],"todos"}
estilista.ejecutar_estilista(prefs, buscar, excluir_ids) -> {"guias", "candidatos": {cat: {"query","resultados"}}}
# B → C
inventario.verificar_inventario(ids, talle) -> {id: {"nombre","categoria","precio","stock_talle","talles_con_stock"}}   # ids inexistentes: se omiten
inventario.armar_conjuntos(verificados, presupuesto, prendas_buscadas)
    -> {"viable", "conjuntos":[{"items","total","puntaje"}], "diagnostico":{"restriccion","categoria","detalle","falta", ...}}
negociador.ids_aptos(formalidad_min, temporada) -> [id]
negociador.negociar(prefs, diagnostico, ids_candidatos, aptos) -> (texto, ids_ofrecidos)
```
`score` = 1 − distancia coseno. `diagnostico.restriccion ∈ {sin_candidatos, stock, presupuesto}` (de `armar_conjuntos`; extra: `minimo` y `mas_baratos` en presupuesto, `otros_talles` en stock). El grafo agrega `evidencia` (nodo `sin_evidencia`, con `categorias`, `motivos`, `intentos`).

## Eventos (claves fijas)
`EVENTOS` en `backend/app/contrato.py` es un dict **clave → nombre** (`nombre_evento(clave)`, p. ej. «un casamiento de noche»; se usa en las queries y en los prompts); `Evento = Literal[tuple(EVENTOS)]` tipa `Preferencias.evento`. 9 claves: `casamiento_dia`, `casamiento_noche`, `cumpleanos`, `evento_corporativo`, `fiesta_casual`, `gala`, `graduacion`, `bautismo`, `otro`.

| Clave | `formalidad_min` (guía) | Guía |
|---|---|---|
| `casamiento_dia` | 2 | `casamiento_dia.md` |
| `casamiento_noche` | 4 | `casamiento_noche.md` |
| `cumpleanos` | 1 | `cumpleanos.md` |
| `evento_corporativo` | 2 | `evento_corporativo.md` |
| `fiesta_casual` | 1 | `fiesta_casual.md` (incluye fiesta en la playa / al aire libre) |
| `gala` | 5 | `gala.md` |
| `graduacion` | 4 | `graduacion.md` |
| `bautismo` | 3 | `bautismo.md` |
| `otro` | — (sin mínimo) | no tiene; se apoya en las fichas y en `colores_y_telas.md` (`evento: general`) |

- **Mapeo:** "casamiento" sin momento no define evento (el validador lo pide); con momento va a `casamiento_dia` / `casamiento_noche`. Si ya se habló de un casamiento y ahora aclara el horario, el Intérprete devuelve la clave completa. Lo que no encaja en ninguna clave (cena, fiesta en la playa, comunión…) es `otro` y **no se pregunta**: se responde con una advertencia visible («No tengo una guía de estilo para tu evento…») y sin formalidad mínima. Evento de trabajo o cena de fin de año de la empresa → `evento_corporativo`; recibida o fiesta de egresados → `graduacion`.
- **Inconsistencia conocida:** el prompt manda «fiesta en la playa» a `otro`, pero `fiesta_casual.md` incluye una sección de playa/aire libre (solo se cita si el evento es `fiesta_casual`). Decidir una de las dos y alinear prompt, guía y esta tabla.
- **Formalidad mínima:** lookup exacto por clave (`relevancia.formalidad_minima`, que lee el front matter vía `rag.formalidad_por_evento`), sin similitud ni `UMBRAL_GUIA`. Los valores de la tabla son los de `data/guias/*.md` hoy; la tabla y los archivos deben coincidir.
- **Validación al indexar:** `rag.indexar_guias` falla si una guía declara un `evento` fuera de las claves (salvo `general`).
- Se quitaron las guías `cena_cocktail` y `fiesta_playa`: ya no son claves (un cóctel o una cena son `otro`; la playa quedó dentro de `fiesta_casual`).
- Si se agrega o quita una clave: `EVENTOS` en `contrato.py`, la guía correspondiente, el prompt del Intérprete (`pasos_llm.py`), `NOMBRE_EVENTO` en `frontend/src/format.ts`, `ocasiones` de `productos.json` y esta tabla.

## Categorías (claves fijas)
Conjunto cerrado de 8 claves, fuente de verdad `CATEGORIAS` en `backend/app/contrato.py`: `saco`, `camisa`, `pantalon`, `vestido`, `falda`, `blusa`, `zapatos`, `corbata` (prefijo de id: SAC, CAM, PAN, VES, FAL, BLU, ZAP, COR). Se usan en: catálogo (`productos.json`), filtro de Chroma/Mongo, validación de `/api/catalogo` (422 si no es una clave), `Preferencias.prendas_buscadas` y `prendas_propias[].categoria`, y el frontend (`Swatch.tsx`, `format.ts`).

> **Implementado (C5):** igual que el evento, la categoría es una **clave fija**: `Categoria = Literal[...]` en `contrato.py`, usada en `PrendaPropia.categoria` y `Preferencias.prendas_buscadas`, así que el Intérprete no puede devolver texto libre (los sinónimos como blazer→saco se resuelven en el prompt). Lo que la persona pide comprar y no encaja en ninguna clave va a `Preferencias.prendas_no_disponibles` con el nombre que usó: **no se descarta ni se reemplaza por `saco`**. Si no queda ninguna prenda buscada, el `validador` avisa ("No tenemos cartera en el catálogo.") y pregunta qué prendas quiere, dentro de la misma pregunta de datos obligatorios. Si pidió algo que no hay y algo que sí, se busca lo que sí y se avisa en `advertencias`. `NOMBRE_CATEGORIA` da el nombre para mostrar (pantalon → pantalón). Si se agrega/quita una clave: `CATEGORIAS`, `NOMBRE_CATEGORIA`, prefijo de id, `Swatch.tsx`, `format.ts`, `productos.json` y guías.

## Datos
### `data/productos.json` (80 productos, 8 categorías × 10)
```json
{ "id": "SAC-002", "nombre": "...", "categoria": "saco", "descripcion": "texto semántico",
  "metadata": {"color","color_hex","formalidad","temporada","material","ocasiones":[...]},
  "precio": 198500, "stock": {"XS":0,"S":1,"M":3,"L":2,"XL":1} }
```
Id: `ABC-123` (3 letras de categoría + 3 dígitos). `temporada ∈ {verano, invierno, media estación, todo el año}` (`media estación` y `todo el año` valen para cualquier época). `ocasiones` ∈ {casamiento_dia, casamiento_noche, gala, graduacion, bautismo, evento_corporativo, cumpleanos, fiesta_casual}.
Origen: catálogo de Martin; `backend/scripts/importar_productos.py` lo convierte (temporadas con `_` → con espacios, agrega `color_hex`) y valida.

### `data/guias/*.md` (9 guías: 8 eventos + `colores_y_telas`)
Una guía por clave de evento (ver *Eventos*), más `colores_y_telas.md` (`evento: general`). El responsable del RAG puede sobrescribir el contenido; deben mantenerse las claves y los `formalidad_min` de la tabla.
Front matter `evento`, `formalidad_min`; secciones `##` = un chunk cada una. `colores_y_telas.md` es `evento: general` (no define formalidad mínima).

### MongoDB `outfits_tp`
- `productos`: `{_id, nombre, categoria, precio, stock:{XS..XL}}`, índice `(categoria, precio)`. **Operaciones:** `$in` por ids (verificación), `stock.<talle> > 0` y `precio <= tope` (alternativas del Negociador).
- `conversaciones` y `conversaciones_writes`: checkpointer de LangGraph (estado por `thread_id`). **Operación:** guardar y recuperar el estado de la conversación; `GET /api/sesiones/{id}` lo lee.

### Chroma
- `productos`: documento = `descripcion`; metadata `id, nombre, categoria, color, color_hex, formalidad, temporada, material, ocasiones` (CSV: Chroma no admite listas).
- `guias`: un chunk por sección; metadata `fuente, seccion, evento, formalidad_min`.
- **Nunca** talle, precio ni stock.
