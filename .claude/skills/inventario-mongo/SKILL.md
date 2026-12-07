---
name: inventario-mongo
description: Trabajar en el inventario y la base documental de Hilván (MongoDB: productos, stock por talle, armado de conjuntos, puntaje, Negociador). Usar al tocar precios, stock, restricciones o el checkpointer.
---
# Inventario en MongoDB

Leer `docs/specs/04-inventario-mongo.md`.

## Reglas
- **Precio, talle y stock salen solo de Mongo.** Ni el LLM ni Chroma los deciden.
- Colección `productos`: `{_id, nombre, categoria, precio:int, stock:{XS,S,M,L,XL}}`. El `_id` es el id de `productos.json`.
- `armar_conjuntos` solo recibe candidatos **ya aprobados** por Check Relevance. El presupuesto cuenta solo prendas del catálogo.
- El diagnóstico de no viabilidad es uno de `sin_candidatos | stock | presupuesto` y siempre lleva `falta` o `otros_talles` cuando corresponde.
- Los `$set`/upserts del seed son idempotentes (`replace_one(..., upsert=True)`); no usar `bulk_write` con `UpdateOne` si se prueba con mongomock.

## Procedimiento: agregar una restricción o un criterio de puntaje
1. Modificar `inventario.py` (B). Mantener la firma de `verificar_inventario` y `armar_conjuntos`.
2. Si cambia el diagnóstico: actualizar `_fallback_negociacion` y la rama de sugerencias en `grafo.n_negociador`, el spec 04 y `frontend/src/types.ts` (campo `diagnostico`).
3. Agregar/ajustar un caso en `backend/eval/casos.json` que lo ejerza.
4. `make seed && make eval`.

## Negociador
Tools: `consultar_inventario(ids)` y `buscar_alternativas(categoria, precio_max?)` (limitada a `ids_aptos`: formalidad y temporada; el talle ya viene fijo). Orden: otro talle → otro producto en presupuesto → subir presupuesto diciendo cuánto → otra prenda. Hasta 2 opciones, siempre pregunta. El agente solo propone ids y talles: `validar_opcion` verifica contra Mongo y `redactar` escribe precios y totales. Si cambia el diagnóstico, actualizar también `redactar`.

## Verificación manual
`curl localhost:8000/api/productos/SAC-002` · `curl "localhost:8000/api/catalogo?categoria=saco&talle=M"`.
