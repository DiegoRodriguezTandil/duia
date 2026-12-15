# CLAUDE.md · Hilván (TP6 · Módulo 6 · Tema 2)

Asistente conversacional que arma un conjunto de ropa para una fiesta combinando lo que dice la persona, las prendas que ya tiene y el catálogo de una tienda ficticia. Diplomatura en IA · *Tecnologías Emergentes para Aprendizaje Automático e IA (2026)*. Idioma del proyecto: **español** (código de dominio, prompts, UI, docs).

## Principio rector
**Los LLM deciden lo subjetivo; el código verifica lo objetivo.** Precio, talle y stock salen SOLO de MongoDB, nunca del LLM ni de Chroma. Ningún dato numérico del catálogo se indexa en Chroma.

## Stack
| Capa | Tecnología |
|---|---|
| Frontend | Vite + React + TypeScript (`frontend/`), nginx en Docker |
| Backend | Python 3.12, FastAPI (`backend/app/api.py`), uv |
| Orquestación | LangGraph (grafo, estado, checkpointer en Mongo) |
| LLM / tools | LangChain + `ChatGroq`, `@tool`, `with_structured_output` |
| Modelo | Groq `openai/gpt-oss-120b` (agente) · `openai/gpt-oss-20b` (juez, solo eval) |
| Vector store | Chroma (servidor en Docker, distancia coseno) |
| Embeddings | `paraphrase-multilingual-MiniLM-L12-v2` (se calculan en el backend, `llm.embed`) |
| Base documental | MongoDB 7: `productos` (catálogo) y `conversaciones` (checkpointer) |
| Infra | `docker-compose.yml` + `Makefile` |

DeepAgents **no se usa**: el flujo es corto y conocido (se justifica en el informe).

## Comandos
```bash
make start        # construye y levanta TODO (Mongo, Chroma, seed, API, web) → http://localhost:3000
make logs         # logs del backend
make seed         # recarga data/ en Mongo y Chroma
make conexion     # Groq / Mongo / Chroma / embeddings
make eval         # 10 casos: checks automáticos + LLM juez → backend/eval/resultados/
make umbral       # Recall@k, MRR, calibración de UMBRAL_SCORE
make reset        # borra volúmenes
make help         # lista todos los comandos
# desarrollo sin contenedores para app: make dev-bases · make dev-seed · make dev-backend · make dev-frontend
```
Requiere `.env` con `GROQ_API_KEY` (ver `.env.example`). El `.env` real **nunca se sube**.

## Estructura
```
data/productos.json      fuente única: id, nombre, descripcion, metadata, precio, stock  → alimenta Chroma y Mongo
data/guias/*.md          una guía por clave de evento (front matter: evento, formalidad_min); un chunk por sección "##"
backend/app/             PLANO, un archivo por responsabilidad (no crear subcarpetas ni capas extra)
  contrato.py            (los 3) esquemas, estado y firmas acordadas
  config.py · llm.py     (C) env, ChatGroq, embeddings, invocar_estructurado
  rag.py · relevancia.py · estilista.py     (A) Chroma, check relevance 2 capas + rewrite, agente Estilista
  inventario.py · negociador.py             (B) Mongo, armado y puntaje, agente Negociador
  pasos_llm.py · grafo.py · api.py          (C) Intérprete/Recomendador, grafo, FastAPI
backend/scripts/         cargar_mongo (B) · indexar_chroma (A) · seed · probar_conexion · calibrar_umbral · importar_productos (convierte y valida un catálogo) · evaluar_negociador (B)
backend/eval/            casos.json · rubrica_juez.md · correr_eval.py
frontend/src/            App, api.ts, types.ts, format.ts, components/{Chat,Context,Outfit,Ranking,Catalogo,Swatch}
docs/specs/              especificaciones (leer antes de cambiar comportamiento)
docs/Enunciado_TP_Grupal_Modulo_6.pdf   enunciado de la cátedra (requisitos de la entrega)
.claude/skills/          procedimientos para tareas recurrentes
```

## Reglas del proyecto
1. **Contrato primero.** Si cambia una firma de `contrato.py` o el payload de `/api/chat` (`docs/specs/05-api.md`), se actualiza el spec, `frontend/src/types.ts` y se avisa al grupo.
2. **Entre nodos solo viajan datos estructurados.** Lenguaje natural solo en el mensaje del usuario y en la respuesta final.
3. **Agentes vs pasos LLM.** Agentes (eligen tools y cuándo parar): Estilista y Negociador. Pasos LLM (prompt + salida Pydantic; el código decide qué sigue): Intérprete, Rewrite, criterio blando, Recomendador, Juez.
4. **Chroma dice qué sirve; Mongo dice qué se puede comprar.** Estilista no recibe talle ni presupuesto.
5. **Verificador de respuesta:** todo id mencionado debe existir en lo verificado y todo monto en pesos escrito con cifras ("$282.000", "282 mil") debe salir de MongoDB (precios, total, presupuesto, diferencia); si no, se usa el texto determinista y `ui.respaldo` dice por qué (el Negociador arma sus montos por código; ahí solo se controlan ids).
6. **Precedencia de la información:** lo dicho en la conversación > perfil > usuarios similares. (Perfil y filtrado colaborativo del prototipo quedan fuera del alcance: no hay datos de usuarios.) Una **búsqueda nueva** (otro evento) arranca de cero salvo el talle; si el turno anterior fue una pregunta del Validador, lo que se responde se suma sin borrar nada (`fusionar`).
7. **Evidencia insuficiente:** una categoría sin productos relevantes tras 2 reintentos → no recomienda. Si solo falta la guía → responde con advertencia.
8. **Datos obligatorios** (evento, talle, presupuesto y qué prendas comprar) se piden **todos juntos en una sola pregunta**; sin prenda no se asume un saco. Si pide algo que no es una de las 8 categorías (cartera, sombrero…), se avisa que no está en el catálogo.
9. **Orden del Negociador:** otro talle → otro producto en presupuesto → subir presupuesto (diciendo cuánto) → otra prenda; hasta 2 opciones y siempre pregunta.
10. **No hay tests unitarios** (acuerdo del grupo, fuera de scope). Sí hay evaluación de ≥5 casos (`make eval`) con checks automáticos + LLM juez distinto del modelo del agente y revisión manual de al menos una evaluación.
11. **Specs siempre al día (SIEMPRE):** todo cambio de código, datos o contrato actualiza `docs/specs/` (y CLAUDE.md/skills si corresponde) **en el mismo cambio**. Si el código y el spec difieren, el spec dice cuál es el estado actual y cuál el diseño acordado pendiente.
12. **Eventos y categorías son claves fijas** (`EVENTOS`: dict clave → nombre, 9 claves incluido `otro`; `CATEGORIAS`: 8): nada de texto libre en el contrato. La formalidad mínima del evento se **lee** de su guía por clave; las citas son solo de la guía del evento pedido o la general. Detalle en `docs/specs/02-contrato-datos.md`.
13. **Secretos:** nada de claves en código, specs ni commits. Cada integrante usa su propia key de Groq.

## Desviaciones respecto de `TP6_Acuerdos_del_grupo.pdf`
- Interfaz: **React + FastAPI** en lugar de Streamlit (el enunciado admite "una API con documentación interactiva" → `/docs`).
- Backend en `backend/` (el resto de la estructura plana `app/ scripts/ eval/` se conserva) y se agregó `api.py`.
- Chroma corre como **servidor** en Docker (`CHROMA_HOST`); sin esa variable usa modo persistente local.
- Mongo local en Docker por defecto; para Atlas basta cambiar `MONGODB_URI` en `.env` y quitar `mongo` del compose.
- `Estado.mensajes` usa el reductor `add_messages`; se agregó `Estado.ui` y `Estado.ranking`.
- Talles del catálogo: `XS…XL` (contrato), no numéricos como en el prototipo HTML.

## Pendientes conocidos
- **Evaluación:** `make eval` (10 casos) pasa todos los chequeos automáticos; el juez (`gpt-oss-20b`) puntúa bajo C1 (evidencia, fundamentación y acción = 3), C8 (acción = 1) y C9 (fundamentación = 1). Es un juez complementario: ver `INFORME.md §6` y el hallazgo concreto. Los resultados pueden variar entre corridas (LLM).
- **Cuota de Groq:** una cuenta gratuita consume buena parte de la cuota diaria de `gpt-oss-120b` con `make eval` completo; para casos sueltos: `docker compose exec backend python -m eval.correr_eval --solo C1_tipico`. Cada integrante usa su propia key.
- **`UMBRAL_SCORE=0.25`** calibrado con `make umbral` (12 consultas, Recall@5 0.91, MRR 0.94): se mantiene, es solo un piso (los scores de relevantes y no relevantes se solapan). Repetir si cambia el catálogo o el modelo de embeddings.
- **Verificador de montos:** solo detecta montos con cifras; no detecta «doscientos mil» ni afirmaciones cualitativas sobre el precio («es el más barato»).
- **Intención clasificada por el LLM** (búsqueda nueva / cambio de preferencia / otra alternativa): si se equivoca, se arrastran o se pierden datos del pedido. Mitigado con definiciones en el prompt y el caso C10.
- **Puntaje de contexto:** color y tela se comparan por coincidencia literal («blanca» no coincide con «blanco»). Las alternativas del Negociador cumplen formalidad y temporada, pero no color ni estilo.
- **Prendas propias** que no encajan en las 8 categorías se omiten sin avisar (las que se piden *comprar* sí se avisan).
- **Inconsistencia a resolver:** el prompt del Intérprete manda «fiesta en la playa» a `otro`, pero `data/guias/fiesta_casual.md` tiene una sección de playa (solo se cita si el evento es `fiesta_casual`).
- **Edición de stock sin autenticación** (`PUT /api/productos/{id}/stock`, pestaña Catálogo): es para escenarios de prueba; no exponer la API fuera de la máquina o poner `PERMITIR_EDITAR_STOCK=0`. `make seed` restablece el stock.
- El frontend recibe `ui.respaldo` (`types.ts`) pero todavía no lo muestra; solo queda en los logs del backend.
- El prototipo sugería subir una foto de una prenda; no se implementó (gpt-oss no es multimodal).

## Skills del proyecto (`.claude/skills/`)
`rag-chroma` · `inventario-mongo` · `grafo-langgraph` · `frontend-react` · `datos-catalogo` · `eval-benchmark` · `stack-docker` · `disponibilidad-talles` (reporte de stock por talle; usa el MCP `mongodb` de `.mcp.json`, solo lectura, con Mongo levantado)
