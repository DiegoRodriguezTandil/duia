---
name: rag-chroma
description: Trabajar en el RAG de Hilván (Chroma, embeddings, Check Relevance, Rewrite, agente Estilista, umbrales). Usar al cambiar la recuperación, indexar datos o calibrar el umbral.
---
# RAG con Chroma

Leer primero `docs/specs/03-rag-chroma.md` y `docs/specs/02-contrato-datos.md`.

## Reglas
- Chroma contiene **descripciones y metadata semántica**. Jamás talle, precio ni stock.
- Metadata de Chroma no admite listas: `ocasiones` va como CSV.
- Distancia coseno; `score = 1 - distancia`. Los embeddings se calculan con `llm.embed` (normalizados) y se pasan explícitos.
- `buscar_productos` y `buscar_guia_estilo` mantienen su firma (contrato). Las tools del Estilista las envuelven con `@tool`.
- El Estilista **no** recibe talle ni presupuesto.

## Procedimiento: cambiar o agregar recuperación
1. Editar `rag.py` / `relevancia.py` (A). Si cambia la firma o el dict devuelto → actualizar `contrato.py`, el spec 02 y avisar a B y C.
2. Reindexar: `make seed` (o `make dev-seed`).
3. Medir: `make umbral` → Recall@1/3/5, MRR y score de relevantes vs no relevantes.
4. Re-correr `make eval` y revisar C1, C3 y C6.

## Procedimiento: calibrar `UMBRAL_SCORE`
1. `make umbral`. Elegir el umbral que deja pasar casi todos los relevantes y corta los no relevantes.
2. Poner el valor en `.env` (`UMBRAL_SCORE=...`) y documentarlo en el INFORME (valores, criterio).

## Check Relevance (orden fijo)
1. Reglas duras (código): categoría, `formalidad >= formalidad_min`, `score >= umbral`.
2. Criterio blando (LLM, `Juicio`): solo ids de la lista recibida.
3. Rewrite de la query de la categoría que falló, máx. `MAX_REINTENTOS` (2). Luego: sin evidencia.

## Errores típicos
- Todo se descarta → umbral alto para el modelo real, o `formalidad_min` mal leída de la guía (front matter).
- `formalidad_min` ausente en los resultados del tool → revisar las claves de `_compactar` en `estilista.py`.
- Versión de servidor Chroma ≠ cliente → ver skill `stack-docker`.
