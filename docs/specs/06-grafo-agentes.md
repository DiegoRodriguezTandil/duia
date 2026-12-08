# 06 · Grafo, agentes y pasos LLM — responsable: C

## Agentes vs pasos LLM
- **Agente** = elige qué tool llamar, con qué argumentos y cuándo parar. Estilista (Chroma, `create_react_agent`) y Negociador (Mongo, `create_agent` con salida estructurada).
- **Paso LLM** = un prompt con salida estructurada (`with_structured_output(Pydantic)`); el código decide qué sigue. Intérprete, criterio blando, Rewrite, Recomendador, Juez.
`llm.invocar_estructurado` intenta `json_schema` y cae a `function_calling` si el modo falla.

## Nodos y rutas (`grafo.py`)
| Nodo | Hace | Termina el turno cuando |
|---|---|---|
| `interprete` | `Preferencias` del último mensaje + contexto; `fusionar`; reinicia campos transitorios. `evento` es una de las 9 claves fijas (`otro` si no encaja; `null` si dice «casamiento» sin horario) | `fuera_de_tema` |
| `validador` | exige evento (si es casamiento, de día o de noche), talle y presupuesto, **todos juntos** en una pregunta; default `prendas_buscadas = [saco]` (hoy también cuando la prenda pedida no es una categoría válida; diseño pendiente: preguntar, ver `02-contrato-datos.md`) | faltan datos |
| `estilista` | agente: 1 búsqueda de guía + 1 por categoría; red de seguridad por código si omite alguna | — |
| `relevancia` | `formalidad_minima(evento)` por clave; solo guías del evento o la general; `evaluar_categoria` por categoría (2 capas + Rewrite) | — |
| `sin_evidencia` | explica qué categoría no tiene evidencia y pregunta cómo seguir | siempre |
| `inventario` | `verificar_inventario`, puntajes, `armar_conjuntos`, ranking | — |
| `recomendador` | explica el mejor conjunto; verifica ids; compone texto + total | siempre |
| `negociador` | agente con diagnóstico sobre el catálogo apto; el código verifica cada opción y redacta; sugerencias para la UI | siempre |

Intenciones: `pedir_alternativa` conserva `ids_mostrados` (se excluyen en la búsqueda); `nueva_busqueda` y `cambio_preferencia` los reinician.

## Persistencia
`MongoDBSaver(client, db, "conversaciones", "conversaciones_writes")`; `thread_id = session_id`. El estado se guarda en cada turno, de modo que "otra alternativa" o un cambio de preferencia conservan evento, talle, presupuesto y prendas propias.

## Verificador de respuesta
`verificar_respuesta(texto, ids_validos)`: todo id `ABC-123` mencionado debe estar en lo verificado o entre las opciones que ofrece el Negociador. Si no → texto determinista. En el Negociador los montos los escribe el código a partir de Mongo (ver `04-inventario-mongo.md`). **Limitación:** no valida montos en el texto libre del Recomendador.

## Prompts
En el código (`pasos_llm.py`, `relevancia.py`, `estilista.py`, `negociador.py`), en español rioplatense. Reglas comunes: no inventar productos, precios ni stock; citar solo guías recuperadas.

## Parámetros (`config.py` / `.env`)
`K_PRODUCTOS=6` · `K_GUIAS=3` · `UMBRAL_SCORE=0.25` · `UMBRAL_GUIA=0.30` · `MAX_REINTENTOS=2` · `MAX_OPCIONES=2`. Temperatura 0.
