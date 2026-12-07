# INFORME · TP6 · Asistente de vestuario (Tema 2)

> Borrador. Cada integrante completa su sección. Los apartados marcados **[COMPLETAR]** dependen de correr el sistema con Groq (`make conexion`, `make umbral`, `make eval`).

## 1. Problema, usuarios y alcance
Una persona busca un conjunto para una fiesta. El asistente registra evento, prendas propias, talle y presupuesto; recupera fichas y guías de estilo; verifica talle, stock y precio en una base; y recomienda un conjunto verificable o, si no es viable, identifica la restricción y pregunta qué cambio aceptaría. Usuarios: invitados a un evento que compran en la tienda ficticia *Hilván*, y la cátedra (evaluación). Alcance y exclusiones: `docs/specs/00-vision-y-alcance.md`.

## 2. Arquitectura y diagrama del flujo
Ver `docs/specs/01-arquitectura.md` (diagramas Mermaid). Resumen: workflow en LangGraph con 2 agentes ReAct (Estilista, Negociador), pasos LLM con salida estructurada (Intérprete, criterio blando, Rewrite, Recomendador, Juez) y nodos de código determinista (Validador, Verificador de inventario, Armador, Verificador de respuesta).

```mermaid
flowchart TD
  S([mensaje]) --> I[Intérprete] --> VAL[Validador]
  VAL -->|faltan datos| F2([pregunta])
  VAL --> ST[Estilista · agente] --> R[Check Relevance + Rewrite]
  R -->|sin evidencia| F3([no recomienda])
  R --> INV[Verificador de inventario]
  INV -->|viable| REC[Recomendador]
  INV -->|no viable| NEG[Negociador · agente]
  REC --> VR[Verificador de respuesta]
  NEG --> VR --> F4([respuesta])
```

### Frameworks y justificación
| Framework | Función | Alternativa descartada |
|---|---|---|
| LangGraph | flujo con bifurcaciones, estado entre turnos y checkpointer | cadena lineal de LangChain: no maneja bien reintentos ni salidas múltiples |
| LangChain | `ChatGroq`, `@tool`, `with_structured_output` | llamadas HTTP directas |
| DeepAgents | **no se usa** | el flujo es corto y conocido; un agente general agregaría costo y variabilidad |
| FastAPI | interfaz de prueba con `/docs` | Streamlit (acordado inicialmente): se eligió API + React por el frontend a medida |

## 3. RAG y corpus (A)
- Corpus: 80 fichas de producto (catálogo de Martin) y 9 guías (33 chunks). Datos sintéticos. Detalle en `docs/specs/03-rag-chroma.md`.
- Estrategia: Chroma con coseno, embeddings multilingües; Check Relevance en dos capas (reglas duras + criterio blando) y Rewrite (≤2 reintentos); evidencia insuficiente → no responde; falta solo la guía → advertencia.
- Métricas de recuperación (`make umbral`): **[COMPLETAR]** Recall@1/3/5 = … · MRR = … · umbral elegido = … (criterio: …).

## 4. Datos y persistencia NoSQL (B)
- `data/productos.json` → Chroma (descripción/metadata) y MongoDB (precio/stock), mismo id.
- Operaciones que resuelve MongoDB: verificar stock y precio por id y talle; buscar alternativas con stock en el talle y bajo un tope de precio; guardar y recuperar el estado de la conversación (checkpointer). Detalle en `docs/specs/04-inventario-mongo.md`.
- Puntaje de compatibilidad (extensión): `0.6·contexto + 0.4·semántica`; comparación de órdenes en la pestaña Ranking. Cómo se verificó: **[COMPLETAR]**.
- Cobertura por talle del catálogo (análisis opcional): **[COMPLETAR]**.

## 5. Orquestación, interfaz y reproducibilidad (C + frontend)
LangGraph, estado y persistencia: `docs/specs/06-grafo-agentes.md`. Interfaz React y API: `docs/specs/05-api.md`, `docs/specs/07-frontend.md`. Reproducción: `README.md` (`make start`).

## 6. Evaluación
Metodología: `docs/specs/08-evaluacion.md`. Comando: `make eval`. Modelo del agente: `openai/gpt-oss-120b`; modelo juez: `openai/gpt-oss-20b`; rúbrica: `backend/eval/rubrica_juez.md`.

### Resultados (pegar la tabla de `backend/eval/resultados/resultados.md`)
**[COMPLETAR]**

| Caso | Entrada | Esperado | Observado | Validación |
|---|---|---|---|---|
| C1 típico | | | | |
| C2 dato faltante | | | | |
| C3 evidencia insuficiente | | | | |
| C4 restricción incumplida | | | | |
| C5 otra alternativa | | | | |
| C6 cambio de preferencia | | | | |
| C7 fuera de tema | | | | |
| C8 agotado en todos los talles | | | | |
| C9 prenda fuera del catálogo | | | | |
| C10 búsqueda nueva | | | | |

### Revisión manual de al menos una evaluación del juez
**[COMPLETAR]** Caso: … · Puntajes del juez: … · Mi revisión: … · ¿Coincide? … · Por qué: …

### Hallazgo concreto
**[COMPLETAR]** Formato: qué pasó → evidencia → causa → qué se hizo o se asume como limitación.

## 7. Limitaciones
- Datos sintéticos y catálogo chico (80 productos); los resultados no generalizan a un catálogo real.
- Sin perfil de usuario ni filtrado colaborativo (sin datos de usuarios).
- Sin fotos de prendas propias (modelo no multimodal).
- El Verificador de respuesta valida ids, no montos en texto libre del Recomendador.
- Las alternativas del Negociador cumplen formalidad y temporada, pero no se filtran por color ni estilo.
- Variabilidad del LLM: un mismo caso puede variar entre corridas.
- Umbral de score calibrado sobre 10 consultas etiquetadas a mano.

## 8. Archivos usados para validar
`backend/eval/casos.json` · `backend/eval/rubrica_juez.md` · `backend/eval/correr_eval.py` · `backend/eval/resultados/` · `backend/scripts/calibrar_umbral.py`.
