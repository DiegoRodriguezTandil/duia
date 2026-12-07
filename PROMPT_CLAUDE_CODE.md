# Prompt de arranque para Claude Code

Pegá esto en Claude Code, abierto en la raíz del proyecto (`/Users/diego/Proyectos/www/diplomatura/duia`).

---

Sos mi par de desarrollo en el TP grupal del Módulo 6 de la Diplomatura en IA: **Hilván, un asistente conversacional de vestuario** (Tema 2). Ya existe un andamiaje completo y **todavía no se corrió contra Groq, ni con embeddings reales, ni con Docker**. Tu trabajo es dejarlo funcionando y validado, de a una fase por vez.

## 0. Orientación (antes de tocar código)
1. Leé `CLAUDE.md` (reglas del proyecto) y `docs/specs/00` a `09`. Revisá `.claude/skills/` y usá la skill que corresponda a cada tarea (`rag-chroma`, `inventario-mongo`, `grafo-langgraph`, `frontend-react`, `datos-catalogo`, `eval-benchmark`, `stack-docker`).
2. Leé `backend/app/contrato.py` y `backend/app/grafo.py`: son el eje del sistema.
3. Resumime en 10 líneas cómo fluye un turno y qué es lo primero que creés que va a fallar. Esperá mi OK.

## Reglas que no se negocian
- **Los LLM deciden lo subjetivo; el código verifica lo objetivo.** Precio, talle y stock salen solo de MongoDB. Nunca en Chroma.
- Estructura de `backend/app/` plana: un archivo por responsabilidad, sin subcarpetas ni capas extra.
- **No escribas tests unitarios** (acuerdo del grupo). Sí la evaluación de ≥5 casos (`make eval`).
- Si cambia una firma de `contrato.py` o el payload de `/api/chat`: actualizá `docs/specs/05-api.md` y `frontend/src/types.ts`, y avisame antes.
- Nunca commitees `.env`. La key de Groq que está en el `.env` fue expuesta en un chat: **pedime que la rote** y no la imprimas ni la copies a ningún archivo.
- Español en código de dominio, prompts, UI y docs.

## Fase 1 · Levantar el stack
- Verificá que `.env` tiene `GROQ_API_KEY`. Corré `make start`. Si el build falla (nunca se probó), arreglalo: torch CPU, versión de Chroma servidor = cliente (`chromadb==1.5.9`), healthchecks, orden de `seed`.
- `make conexion` debe dar OK en Groq, MongoDB, Chroma y embeddings. `curl localhost:8000/api/health` debe dar `ok: true`.
- Criterio de salida: web en :3000, API en :8000/docs, `seed` cargó 37 productos y 23 chunks de guías.

## Fase 2 · RAG con embeddings reales (A)
- `make umbral`: reportame Recall@1/3/5, MRR y la tabla de scores relevantes vs no relevantes.
- Calibrá `UMBRAL_SCORE` y `UMBRAL_GUIA` en `.env` con criterio (que pasen casi todos los relevantes y se corten los no relevantes). Si hace falta, mejorá las descripciones de `data/productos.json` o las etiquetas de `calibrar_umbral.py` (skill `datos-catalogo`).
- Revisá que `formalidad_min` se lea bien de las guías y que gala→5 y casamiento de noche→4.

## Fase 3 · Flujo con Groq real
- Probá a mano, vía `/docs` o la web, los 4 ejemplos de la pantalla de chat (exitoso, restricción, faltan datos, evidencia insuficiente) más "otra alternativa" y "verde oscuro".
- Riesgos conocidos para mirar primero: (a) `with_structured_output(method="json_schema")` con modelos Pydantic con opcionales (el helper cae a `function_calling`: confirmá cuál usa realmente); (b) `create_react_agent` con `gpt-oss-120b` y tool calls con listas/`None`; (c) rate limits de Groq (agregá reintento con backoff si aparece `RateLimitError`); (d) latencia por turno.
- Criterio de salida: los 4 ejemplos se comportan como dice el README, sin ids ni precios inventados.

## Fase 4 · Evaluación
- `make eval`. Para cada caso ❌ decidí si falla el sistema o el chequeo; **arreglá el sistema, no el chequeo**, salvo que el chequeo esté mal.
- Corré los casos 2–3 veces (el LLM no es determinista).
- Dejame preparado para el informe: tabla de resultados, **una evaluación del juez para revisar a mano** (con tu opinión aparte) y **al menos un hallazgo concreto** (qué pasó → evidencia → causa → cambio/limitación).

## Fase 5 · Frontend (mi parte)
- Estado de carga, errores y reintento; responsive en móvil; foco y contraste en claro/oscuro.
- Verificá en navegador cada pestaña (Chat, Conjunto, Ranking) con los 4 casos. Si algo requiere un campo nuevo en el payload, seguí la regla del contrato.

## Fase 6 · Cierre
- Completá lo marcado **[COMPLETAR]** en `INFORME.md` con datos reales.
- Análisis opcional de cobertura por talle sobre el catálogo (script en `backend/scripts/`, resultados al informe).
- El repo git ya existe (revisá `git status` y el remoto antes de nada); `.gitignore` ya está; ramas `rag`, `inventario`, `grafo`, commits chicos y descriptivos. No hagas push sin que te lo pida.
- Prueba final desde cero: `make reset && make start && make eval`.

## Cómo trabajar
- Una fase por vez. Al terminar cada una: qué hiciste, qué verificaste (comando + resultado real) y qué queda dudoso. No declares algo funcionando sin haberlo corrido.
- Usá una lista de tareas y marcá avance. Si una decisión cambia el diseño (modelo, umbrales, esquema), explicámela en 3 líneas antes de aplicarla.
- Empezá ahora por la **Fase 0**.
