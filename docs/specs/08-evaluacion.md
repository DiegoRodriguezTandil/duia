# 08 · Evaluación y validación

Requisito: ≥5 casos con entrada, resultado esperado, salida observada y resultado de la validación; evaluar si recuperó evidencia pertinente, si la respuesta se apoya en ella y si eligió la acción adecuada; informar ≥1 hallazgo concreto.

## Casos (`backend/eval/casos.json`)
| Id | Tipo | Entrada resumida | Esperado |
|---|---|---|---|
| C1 | típico | casamiento de noche en enero, saco+camisa, talle L, $300.000, pantalón negro propio | `recomendacion`; stock en L; total ≤ presupuesto; cita guías |
| C2 | dato faltante | "casamiento de noche, necesito un saco" | `faltan_datos`; pide talle **y** presupuesto en una pregunta |
| C3 | evidencia insuficiente | gala de invierno, falda verde, S, $150.000 | `sin_evidencia` (las faldas de formalidad 5 no son verdes) |
| C4 | restricción incumplida | saco para casamiento, XL, $100.000 | `restriccion` = presupuesto, con `falta` y pregunta |
| C5 | otra alternativa | C1 (talle L, $400.000) + "mostrame otra alternativa" | saco distinto; conserva talle/presupuesto |
| C6 | cambio de preferencia | C1 + "el negro no me convence, ¿bordó?" (casamiento en julio) | saco bordó con stock en L; conserva contexto |
| C7 | fuera de tema | "¿capital de Francia?" | `fuera_de_tema`; no recomienda |
| C8 | agotado en todos los talles | gala en verano, vestido, M, $500.000 | `restriccion`; el único vestido apto (VES-009) tiene stock 0 en todos los talles; no lo recomienda; puede ofrecer otra prenda apta (paso 4 del Negociador) y pregunta |
| C9 | prenda fuera del catálogo | cumpleaños, cartera, S, $80.000 | `faltan_datos`; avisa que no hay carteras, no la reemplaza por otra prenda y pregunta qué prendas quiere |
| C10 | búsqueda nueva | gala con saco verde → "cambio de planes: cumpleaños, vestido, S" | `faltan_datos`; no arrastra color, horario ni prenda propia; conserva el talle y pide el presupuesto |

## Validación en dos capas (`make eval`)
1. **Automática (código, contra MongoDB):** `estado`, `precio_stock_mongo` (precio, talle y stock del conjunto coinciden con Mongo), `dentro_presupuesto`, `ids_existentes`, `cita_guia`, `pregunta_final`, `pide_talle_y_presupuesto`, `no_recomienda`, `diagnostico_presupuesto`, `conserva_contexto`, `distinto_turno_anterior`, `color_pedido:<color>`, `incluye_categorias:<a,b>`.
2. **LLM-as-a-judge:** `JUDGE_MODEL` (`openai/gpt-oss-20b`), distinto del agente. Rúbrica en `backend/eval/rubrica_juez.md`: `evidencia_pertinente`, `respuesta_fundamentada`, `accion_adecuada` (1–5) + comentario. El juez recibe la evidencia (productos desde Mongo, contexto).

Salida: `backend/eval/resultados/resultados.json` y `.md` (entrada, esperado, observado, chequeos, juez, segundos).

## Revisión manual (obligatoria)
Revisar al menos una evaluación del juez a mano (por ejemplo C1 y C4) y registrar en el INFORME si coincide, dónde difiere y por qué. Plantilla en `INFORME.md §Evaluación`.

## Métricas de retrieval (A)
`make umbral`: Recall@k, MRR y calibración del umbral.

## Métricas de inventario y negociación (B)
`docker compose exec backend python -m scripts.evaluar_negociador` (sin LLM). Salida: `eval/resultados/negociador.{md,json}`.

| Métrica | Qué mide |
|---|---|
| Resolución | casos sin conjunto viable en los que se ofrece una opción (y una dentro del presupuesto), buscando solo en candidatos vs en el catálogo apto; violaciones revisadas aparte |
| Abstención | sin solución posible (fuerza bruta, sin `otra_prenda`): no ofrece opciones y pregunta |
| Ranking | MRR y primer resultado relevante, semántico vs híbrido, sobre las etiquetas de `calibrar_umbral.py` |
| Agente (`--agente --n 12`, usa Groq) | propuestas válidas, casos resueltos solo por el respaldo, respeto del orden, tipos repetidos, latencia. Salida: `negociador_agente.{md,json}` |

Los candidatos salen de recuperación + reglas duras, sin el criterio blando del LLM.

## Análisis adicional (opcional, "cuando los datos lo permitan")
- Explicaciones: el desglose de puntajes por candidato (pestaña Ranking).
- Fairness de cobertura por talle sobre el catálogo (ver `04-inventario-mongo.md`).

## Cómo registrar un hallazgo
Formato: *qué pasó → evidencia (id del caso, chequeo/juez) → causa → qué se cambió o se deja como limitación*.
