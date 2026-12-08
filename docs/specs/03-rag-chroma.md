# 03 · RAG y base vectorial (Chroma) — responsable: A

## Corpus
| Colección | Contenido | Chunks | Metadata |
|---|---|---|---|
| `productos` | descripción de cada ficha | 80 | id, nombre, categoria, color, color_hex, formalidad, temporada, material, ocasiones |
| `guias` | guías de estilo por evento, una sección `##` por chunk | 33 | fuente, seccion, evento, formalidad_min |

Embeddings: `paraphrase-multilingual-MiniLM-L12-v2` (corpus en español), normalizados; distancia **coseno** (`configuration={"hnsw": {"space": "cosine"}}`). Los embeddings los calcula `llm.embed` y se pasan a Chroma (`embedding_function=None`).

## Estrategia de recuperación
1. **Estilista (agente)** escribe la query: descripción de la prenda ideal (ocasión, momento, temporada, formalidad, con qué combina, color/tela). Filtro por `categoria` y `excluir_ids`, `k = K_PRODUCTOS` (6). **No recibe talle ni presupuesto.**
2. **Check Relevance, capa 1 — reglas duras (código):** descarta si la categoría no coincide, si `formalidad < formalidad_min` del evento, si la **temporada** de la prenda no coincide con la pedida (`verano`/`invierno`; `todo el año` y `media estación` siempre sirven) o si `score < UMBRAL_SCORE`. Ej.: saco de jean (1) para una gala (5).
3. **Capa 2 — criterio blando (LLM, `Juicio`):** color, estilo, combinación con prendas propias, temporada. Devuelve ids relevantes y un motivo; el código descarta ids que no estaban en la lista.
4. **Rewrite (LLM, `NuevaQuery`):** si una categoría queda sin resultados, reformula solo esa query y reintenta (`MAX_REINTENTOS = 2`).
5. **Sin evidencia:** tras los reintentos, la categoría queda vacía → el grafo **no recomienda** (`estado = sin_evidencia`). Si solo falta la guía del evento (o el evento es `otro`) → recomienda con una advertencia visible.

`formalidad_min` del evento = la que declara la guía de la **clave de evento** (`relevancia.formalidad_minima`, lookup exacto sobre el front matter de las guías; ver *Eventos* en `02-contrato-datos.md`). Para `otro` no hay mínimo (`None`) y se muestra una advertencia. Si una clave no tiene guía indexada, también `None` con advertencia. Las guías se recuperan por similitud para citarlas y para el criterio blando, con estas reglas: (1) solo se usan guías **del evento pedido o la general** (`evento in (clave, general)`) y con `score ≥ UMBRAL_GUIA`; nunca la de un evento parecido; (2) si el Estilista no trajo la guía del evento, `relevancia` la busca con filtro exacto (`rag.buscar_guia_estilo(q, evento=clave)`) para poder citarla; (3) `rag.formalidad_por_evento()` lee el mínimo del front matter, no de Chroma.

## Cómo se respalda la respuesta
El Recomendador cita guías con el formato `fuente#seccion`; el código descarta citas que no estén entre las recuperadas. La UI las muestra como chips.

## Calibración y métricas
`make umbral` (`scripts/calibrar_umbral.py`): Recall@1/3/5 y MRR sobre 10 consultas etiquetadas a mano, y tabla de scores de relevantes vs no relevantes para elegir `UMBRAL_SCORE` (valor inicial 0.25, **a calibrar con los embeddings reales**). Informar en el INFORME: valores obtenidos, umbral elegido y por qué.

## Operaciones
```bash
make seed                       # re-indexa productos y guías
curl localhost:8001/api/v2/heartbeat   # Chroma vivo (puerto 8001 en el host)
```
Extra (A): comparar el orden semántico con el híbrido → pestaña "Ranking".
