# 03 · RAG y base vectorial (Chroma) — responsable: A

## Corpus
| Colección | Contenido | Chunks | Metadata |
|---|---|---|---|
| `productos` | descripción de cada ficha | 80 | id, nombre, categoria, color, color_hex, formalidad, temporada, material, ocasiones |
| `guias` | guías de estilo por evento, una sección `##` por chunk | 37 | fuente, seccion, evento, formalidad_min |

Embeddings: `paraphrase-multilingual-MiniLM-L12-v2` (corpus en español), normalizados; distancia **coseno** (`configuration={"hnsw": {"space": "cosine"}}`). Los embeddings los calcula `llm.embed` y se pasan a Chroma (`embedding_function=None`).

## Estrategia de recuperación
1. **Estilista (agente)** escribe la query: descripción de la prenda ideal (ocasión, momento, temporada, formalidad, con qué combina, color/tela). Filtro por `categoria` y `excluir_ids`, `k = K_PRODUCTOS` (6). **No recibe talle ni presupuesto.**
2. **Check Relevance, capa 1 — reglas duras (código):** descarta si la categoría no coincide, si `formalidad < formalidad_min` del evento, si la **temporada** de la prenda no coincide con la pedida (`verano`/`invierno`; `todo el año` y `media estación` siempre sirven) o si `score < UMBRAL_SCORE`. Ej.: saco de jean (1) para una gala (5).
3. **Capa 2 — criterio blando (LLM, `Juicio`):** color, estilo, combinación con prendas propias, temporada. Devuelve ids relevantes y un motivo; el código descarta ids que no estaban en la lista.
4. **Rewrite (LLM, `NuevaQuery`):** si una categoría queda sin resultados, reformula solo esa query y reintenta (`MAX_REINTENTOS = 2`).
5. **Sin evidencia:** tras los reintentos, la categoría queda vacía → el grafo **no recomienda** (`estado = sin_evidencia`). Si solo falta la guía (ninguna supera `UMBRAL_GUIA`) → recomienda con una advertencia visible.

`formalidad_min` del evento — **estado actual (código):** `evento` es texto libre y se toma la de la guía **específica** (no `general`) más parecida con `score ≥ UMBRAL_GUIA` (`relevancia.formalidad_minima`).

`formalidad_min` del evento — **diseño acordado (pendiente):** guía de **9 claves fijas** sobrescrita por el responsable del RAG. El Intérprete normaliza el evento a una de las claves y `formalidad_min` se lee de esa clave (lookup exacto, sin `UMBRAL_GUIA`). Si el evento no encaja en ninguna clave: se pregunta al usuario cuál es, en vez de adivinar. Impacto en código: `contrato.Preferencias.evento` (enum), `pasos_llm.py` (prompt del Intérprete), `relevancia.py` (`formalidad_minima`), `rag.indexar_guias`. Hay que actualizar también los casos de `backend/eval/casos.json` y `calibrar_umbral.py`.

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
