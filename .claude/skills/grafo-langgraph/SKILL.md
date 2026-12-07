---
name: grafo-langgraph
description: Modificar el workflow agéntico de Hilván (LangGraph, Intérprete, Validador, Recomendador, agentes ReAct, checkpointer, prompts). Usar al agregar nodos, rutas, intenciones o cambiar prompts.
---
# Grafo LangGraph

Leer `docs/specs/01-arquitectura.md` y `docs/specs/06-grafo-agentes.md`.

## Reglas
- **Agente** (elige tools y cuándo parar): Estilista, Negociador. **Paso LLM** (prompt + `with_structured_output`, el código decide): resto.
- Entre nodos solo datos estructurados (`Estado`). El lenguaje natural solo en el mensaje del usuario y en la respuesta final.
- Todo nodo que termina el turno devuelve `_terminar(...)` (respuesta + `ui` con `estado` + `AIMessage`). La ruta usa `ui.estado` para decidir `END`.
- Los campos transitorios se reinician en `n_interprete` (`CAMPOS_TRANSITORIOS`). Persisten `mensajes`, `preferencias`, `ids_mostrados`.
- Nada objetivo (precio, stock, talle, ids) lo produce el LLM: pasa por `verificar_respuesta` o se arma desde Mongo.
- Pedir datos obligatorios (evento, talle, presupuesto): todos juntos en **una** pregunta.

## Procedimiento: agregar una intención
1. Sumarla a `INTENCIONES` y a la descripción de `Preferencias.intencion` (`contrato.py`) y a `SISTEMA_INTERPRETE`.
2. Decidir su efecto en `n_interprete` (¿reinicia `ids_mostrados`? ¿termina el turno?) y en `fusionar`.
3. Agregar un caso en `backend/eval/casos.json`.

## Procedimiento: agregar un nodo
1. Función `n_xxx(s: Estado) -> dict` en `grafo.py`; registrarlo en `construir_grafo` con sus aristas.
2. Si termina el turno, usar `_terminar`. Si agrega campos al estado, declararlos en `contrato.Estado`.
3. Actualizar el diagrama de `01-arquitectura.md` y la tabla de nodos de `06-grafo-agentes.md`.

## Procedimiento: cambiar un prompt
Prompts en español rioplatense dentro de `pasos_llm.py`, `relevancia.py`, `estilista.py`, `negociador.py`. Después: `make eval` y comparar contra `resultados.md` anterior.

## Probar sin Groq
Para validar el cableado se pueden monkeypatchear `invocar_estructurado` y `get_llm` de los agentes con un `BaseChatModel` falso y usar `construir_grafo(InMemorySaver())`. Eso valida rutas y verificadores, **no** la calidad del modelo.

## Errores típicos
- 503 en `/api/chat` con `BadRequestError` de Groq → el modo `json_schema` no acepta el esquema: el helper ya reintenta con tool calling; revisar campos opcionales del modelo Pydantic.
- Se pierde contexto entre turnos → falta `thread_id`/`session_id` o el checkpointer no apunta a Mongo.
