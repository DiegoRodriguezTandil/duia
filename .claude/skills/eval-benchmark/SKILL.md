---
name: eval-benchmark
description: Agregar, correr e interpretar la evaluación de Hilván (casos, chequeos automáticos, LLM juez, revisión manual, hallazgos para el informe). Usar antes de entregar o al cambiar el comportamiento.
---
# Evaluación

Leer `docs/specs/08-evaluacion.md`. Archivos: `backend/eval/casos.json`, `rubrica_juez.md`, `correr_eval.py`.

## Correr
`make eval` → `backend/eval/resultados/resultados.md` y `.json`. Un caso: `docker compose exec backend python -m eval.correr_eval --solo C4_restriccion_incumplida`. Sin juez: `--sin-juez`.

## Agregar un caso
1. Entrada en `casos.json`: `id`, `nombre`, `turnos` (lista de mensajes del usuario), `esperado: {descripcion, estado, chequeos}`.
2. `estado` ∈ `recomendacion | faltan_datos | restriccion | sin_evidencia | fuera_de_tema`.
3. Chequeos disponibles: `estado`, `precio_stock_mongo`, `dentro_presupuesto`, `ids_existentes`, `cita_guia`, `incluye_categorias:a,b`, `pregunta_final`, `pide_talle_y_presupuesto`, `no_recomienda`, `diagnostico_presupuesto`, `conserva_contexto`, `distinto_turno_anterior`, `color_pedido:<color>`. Para uno nuevo, sumarlo a `chequear()` en `correr_eval.py`.
4. Mantener al menos: típico, dato faltante, evidencia insuficiente, restricción incumplida y uno a elección.

## Interpretar
- Chequeo ❌ = falla verificable (dato de Mongo, estado, contexto). Corregir el sistema, no el chequeo.
- Juez bajo con chequeos ✅ = sospechar de la respuesta en texto libre o de la rúbrica. **Revisar a mano** al menos una evaluación (obligatorio) y anotar si coincide con el juez.
- Variabilidad: el LLM es no determinista; correr 2–3 veces antes de concluir.

## Hallazgo para el informe (≥1)
Formato: *qué pasó → evidencia (caso, chequeo o juez) → causa → cambio realizado o limitación asumida*. Ejemplos de qué buscar: primer candidato semántico agotado (C1), evento que no figura en las guías (advertencia), umbral que descarta de más, confusión de color en C6.

## Antes de entregar
`make reset && make start && make eval` desde copia limpia; pegar la tabla en `INFORME.md`.
