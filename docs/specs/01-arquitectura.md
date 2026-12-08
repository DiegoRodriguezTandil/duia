# 01 · Arquitectura

```mermaid
flowchart LR
  U[Usuario · React] -->|POST /api/chat| API[FastAPI]
  API --> G[Grafo LangGraph]
  G <-->|checkpointer| M[(MongoDB<br/>conversaciones)]
  G --> E[Estilista · agente]
  E -->|buscar_guia_estilo / buscar_productos| C[(Chroma<br/>productos · guias)]
  G --> V[Verificador de inventario]
  V -->|precio · talle · stock| P[(MongoDB<br/>productos)]
  G --> N[Negociador · agente]
  N --> P
  G --> L[[Groq<br/>gpt-oss-120b]]
```

## Flujo del grafo (un turno)
```mermaid
flowchart TD
  S([mensaje]) --> I[Intérprete · paso LLM]
  I -->|fuera_de_tema| F1([responde y espera])
  I --> VAL[Validador · código]
  VAL -->|faltan evento/talle/presupuesto| F2([pregunta todo junto])
  VAL --> ST[Estilista · agente ReAct]
  ST --> R[Check Relevance<br/>1 reglas duras · 2 criterio blando]
  R -->|categoría sin evidencia| RW[Rewrite · máx 2 reintentos]
  RW --> R
  R -->|sin evidencia tras reintentos| F3([sin evidencia: no recomienda])
  R --> INV[Verificador de inventario + puntaje · código]
  INV -->|hay conjunto viable| REC[Recomendador · paso LLM]
  INV -->|ninguno viable| NEG[Negociador · agente ReAct]
  REC --> VR[Verificador de respuesta · código]
  NEG --> VR
  VR --> F4([respuesta y espera])
```
Las salidas terminan el turno; el estado queda en Mongo (`thread_id = session_id`) y así se mantiene el contexto.

## Responsabilidades
| Nodo | Tipo | Archivo | Dueño |
|---|---|---|---|
| Intérprete | paso LLM (`Preferencias`) | `pasos_llm.py` | C |
| Validador | código | `grafo.py` | C |
| Estilista | **agente** (tools Chroma) | `estilista.py` | A |
| Check Relevance + Rewrite | código + paso LLM | `relevancia.py` | A |
| Verificador de inventario, Armador, puntaje | código sobre Mongo | `inventario.py` | B |
| Negociador | **agente** (tools Mongo) | `negociador.py` | B |
| Recomendador | paso LLM (`Recomendacion`) | `pasos_llm.py` | C |
| Verificador de respuesta | código | `pasos_llm.py` | C |

## Decisiones de diseño
- **Chroma dice qué sirve; Mongo dice qué se puede comprar.** Talle, stock y precio cambian y no son semánticos: nunca se indexan.
- **Cada guía declara `formalidad_min`** (gala = 5, casamiento de noche = 4…). Hay una guía por cada una de las claves fijas de evento (ver `02-contrato-datos.md`); `otro` no tiene mínimo. Cada producto declara `formalidad` 1–5. Ambos lados comparten el id de producto. La formalidad mínima del evento **se lee** del front matter de su guía (por clave); las citas del Recomendador solo vienen de la guía del evento pedido o de la general.
- **Agentic RAG de la clase, adaptado:** Agent → Tool → Check Relevance → Rewrite → Generate. El Rewrite reformula solo la query de la categoría que falló y la manda directo al retriever, porque la intención ya está estructurada en el estado.
- **Frameworks:** LangChain (LLM, tools, salida estructurada) · LangGraph (grafo, estado, checkpointer) · FastAPI (interfaz de prueba) · Chroma (vectores) · MongoDB (catálogo y estado). DeepAgents no se usa: flujo corto y conocido.
- **Modelo juez distinto del agente** (`gpt-oss-20b` vs `gpt-oss-120b`) para no autoevaluarse.

## Datos y procedencia
`data/productos.json` y `data/guias/*.md` son **sintéticos**, escritos para este TP (tienda ficticia). Un solo `productos.json` alimenta ambas bases: `indexar_chroma` toma descripción y metadata; `cargar_mongo` toma precio y stock.
