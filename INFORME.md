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
| FastAPI + React | API con documentación interactiva (`/docs`) y web con chat, conjunto, ranking y catálogo | Streamlit (acordado inicialmente): ver sección 5 |

## 3. RAG y corpus (A)
- Corpus: 80 fichas de producto (catálogo de Martin) y 9 guías (33 chunks). Datos sintéticos. Detalle en `docs/specs/03-rag-chroma.md`.
- Estrategia: Chroma con coseno, embeddings multilingües; Check Relevance en dos capas (reglas duras + criterio blando) y Rewrite (≤2 reintentos); evidencia insuficiente → no responde; falta solo la guía → advertencia.
- Métricas de recuperación (`make umbral`, `backend/scripts/calibrar_umbral.py`): 12 consultas etiquetadas a mano sobre `data/productos.json` (2 a 4 productos relevantes cada una; 31 en total), `k = 6` productos por consulta, embeddings reales `paraphrase-multilingual-MiniLM-L12-v2` en el contenedor del backend.

  | Métrica | Valor |
  |---|---|
  | Recall@1 | 0.38 |
  | Recall@3 | 0.68 |
  | Recall@5 | 0.91 |
  | MRR | 0.94 |

  - **Lectura.** El MRR indica que el primer producto relevante casi siempre aparece en los primeros puestos. El Recall@1 parece bajo, pero con 2 a 4 relevantes por consulta el máximo posible en el primer puesto es 0.42 en promedio (solo cabe uno de los relevantes): se logra 0.38. Con 5 resultados ya se recupera el 91 % de los relevantes; 28 de los 31 etiquetados aparecen entre los 6 primeros.
  - **Scores (1 − distancia coseno) de lo recuperado.** Relevantes: mínimo 0.31, media 0.68. No relevantes: máximo 0.79, media 0.59. Las dos distribuciones se solapan, así que el score por sí solo no separa lo relevante de lo que no lo es.

    | Umbral | Relevantes que pasan | No relevantes que pasan |
    |---|---|---|
    | 0.15 | 28/28 | 44/44 |
    | 0.20 | 28/28 | 44/44 |
    | **0.25** | 28/28 | 42/44 |
    | 0.30 | 28/28 | 40/44 |
    | 0.35 | 27/28 | 40/44 |
    | 0.40 | 27/28 | 40/44 |

  - **Umbral elegido: `UMBRAL_SCORE = 0.25` (se mantiene el valor inicial).** Criterio: los dos errores no cuestan lo mismo. Descartar un producto relevante lleva a un falso «sin evidencia» (el sistema no recomienda algo que existe), mientras que dejar pasar uno irrelevante lo corrige después el criterio blando (LLM) o las reglas duras de formalidad y temporada. Con 0.25 se conservan los 28 relevantes con un margen de 0.06 sobre el mínimo observado (0.31); 0.30 filtraría 2 irrelevantes más pero queda a 0.01 del mínimo, y 0.35 ya pierde un relevante.
  - **Alcance y límites.** El umbral actúa como piso contra resultados claramente fuera de tema (filtra pocos casos: 2 de 44), no como filtro de relevancia: el filtrado fino lo hacen las reglas duras y el criterio blando. Son solo 12 consultas y las etiquetas son un juicio manual estricto: varios «no relevantes» con score alto son prendas razonables que no se marcaron (p. ej. otro saco formal para el mismo evento), por lo que no conviene leer esos valores como errores del retriever. Los 28 relevantes son una muestra chica: el umbral conviene revisarlo si cambia el catálogo (`make umbral`).

## 4. Datos y persistencia NoSQL (B)
- `data/productos.json` → Chroma (descripción/metadata) y MongoDB (precio/stock), mismo id.
- Operaciones que resuelve MongoDB: verificar stock y precio por id y talle; buscar alternativas con stock en el talle y bajo un tope de precio; guardar y recuperar el estado de la conversación (checkpointer). Detalle en `docs/specs/04-inventario-mongo.md`.
- Cómo se verificó: (1) Chroma y MongoDB tienen los mismos 80 ids y la metadata de Chroma no contiene precio, stock ni talle (consulta directa a las dos bases); (2) en la evaluación, el chequeo `precio_stock_mongo` compara cada producto recomendado con MongoDB (precio y stock en el talle) y `dentro_presupuesto` el total; (3) la persistencia del estado se comprueba con los casos de dos turnos (C5 *otra alternativa* y C6 *cambio de preferencia*, chequeo `conserva_contexto`) y C10 (*búsqueda nueva*, chequeo `no_arrastra`).
- Negociador: cuando no hay conjunto viable busca en todo el catálogo apto por formalidad y temporada. El agente propone solo ids y talles; el código verifica stock y presupuesto en MongoDB, calcula los totales y redacta la respuesta.

### Puntaje de compatibilidad (extensión)
`híbrido = 0.6·contexto + 0.4·semántica`, con `contexto = 0.30·formalidad + 0.20·temporada + 0.20·disponibilidad + 0.15·precio + 0.15·detalles`. La pestaña Ranking compara el orden semántico con el híbrido.

**Cómo se verificó**

1. *Prueba controlada* (recuperación y reglas duras, sin el criterio blando del LLM): saco bordó para casamiento de noche, talle L, $300.000 para dos prendas.

| Saco | Semántica | Contexto | Híbrido | Precio |
|---|---|---|---|---|
| SAC-008 | 0.540 | 0.952 | **0.787** | $198.000 |
| SAC-007 | 0.667 | 0.835 | 0.768 | $210.000 |
| SAC-009 | 0.769 | 0.745 | 0.755 | $340.000 |

El orden se invierte: el color pedido y el precio dentro de la cuota por prenda pesan más que la diferencia semántica.

2. *Flujo completo* (con el criterio blando): en cinco pedidos, ninguna de las cinco listas con dos o más candidatos elegibles cambió de orden. Los cambios de posición que muestra la pestaña Ranking involucraron productos que las reglas o el criterio blando ya habían dejado afuera.

**Interpretación:** entre los candidatos elegibles, formalidad y disponibilidad (y temporada, en verano o invierno) valen 1 para todos, así que solo desempatan precio, detalles y semántica. El puntaje reordena cuando la persona pide un color o tela, o cuando algún candidato supera la cuota de presupuesto por prenda. La comparación con MRR está más abajo.

### Cobertura por talle del catálogo
Calculada sobre `data/productos.json`: productos con stock en cada talle y categorías (de 8) con al menos uno.

| Talle | Todo el catálogo (de 80) | Formalidad ≥4 (de 32) | Formalidad 5: categorías cubiertas |
|---|---|---|---|
| XS | 64 | 24 | 6/8 (sin saco ni zapatos) |
| S | 63 | 22 | 8/8 |
| M | 60 | 21 | 6/8 (sin saco ni zapatos) |
| L | 60 | 26 | 7/8 (sin vestido) |
| XL | 64 | 22 | 7/8 (sin blusa) |

Con todo el catálogo y con formalidad ≥4, los cinco talles cubren las 8 categorías, y el precio promedio del producto más barato por categoría es parecido ($35.000 a $37.500 y $105.000 a $107.500). Las brechas aparecen al combinar restricciones: con formalidad ≥4 en verano no hay saco en XS ni en M, y en formalidad 5 solo S cubre todas las categorías. Es una limitación del catálogo sintético; no se analizan atributos de personas.

### Calidad de la negociación y del ranking
Medidas con `python -m scripts.evaluar_negociador`, sin LLM: los candidatos salen de la recuperación más las reglas duras, y las opciones las genera el código de respaldo.

**Resolución.** Sobre una grilla de eventos, temporadas, prendas, talles y presupuestos quedan 906 casos distintos sin conjunto viable (750 por presupuesto, 156 por stock).

| Dónde busca alternativas | Ofrece alguna opción | Ofrece una dentro del presupuesto | Violaciones |
|---|---|---|---|
| Solo entre los candidatos (alcance anterior) | 782 (86%) | 81 (9%) | 0 |
| En todo el catálogo apto (actual) | 801 (88%) | 151 (17%) | 0 |

- 801 casos tienen alguna solución posible (calculada por fuerza bruta, sin contar "otra prenda") y el sistema actual ofrece opciones en los 801.
- Ampliar la búsqueda casi duplica las opciones que respetan el presupuesto (de 81 a 151).
- "Violaciones" cuenta opciones con stock, precio, formalidad, temporada o total incorrectos, revisadas aparte de la validación del sistema.
- El alcance anterior se simula con el código actual restringido a los candidatos; no es el agente anterior.

**Abstención.** En los 105 casos sin solución posible, la respuesta no ofrece opciones y pregunta cómo seguir (105 de 105).

**Ranking semántico vs híbrido.** Usa las 12 consultas etiquetadas a mano de `calibrar_umbral.py`, con el contexto de cada una definido en el script, repetidas por talle, presupuesto y cantidad de prendas. "Elegibles" son los candidatos que el sistema efectivamente ordena (reglas duras, stock y presupuesto).

| Orden (contexto/semántica) | MRR elegibles | Primero relevante | MRR todos los recuperados | Primero relevante |
|---|---|---|---|---|
| Semántico | 0.894 | 86% | 0.944 | 92% |
| Híbrido 0.4/0.6 | 0.913 | 88% | 0.942 | 89% |
| Híbrido 0.6/0.4 (actual) | 0.913 | 88% | 0.923 | 88% |

Entre los elegibles, el híbrido actual cambia el orden en 38 de 240 listas y mejora levemente el MRR. Sobre todos los recuperados lo empeora: baja productos sin stock o caros que las etiquetas, pensadas para la recuperación, consideran relevantes. Con 12 consultas las diferencias son chicas y no son concluyentes.

**Agente Negociador.** Medido con `openai/gpt-oss-120b` en 12 casos sin conjunto viable, elegidos para repartir tipos de restricción y de salida esperada (`python -m scripts.evaluar_negociador --agente --n 12`, corrida del 08/12/2026). En 11 había solución posible.

| Métrica | Resultado |
|---|---|
| Propuestas del agente que pasan la verificación | 14 de 17 (82%) |
| Casos con solución resueltos por el agente | 9 de 11 |
| Casos con solución resueltos solo por el respaldo | 2 de 11 (en uno el agente terminó con error; en otro su propuesta no era válida) |
| Respeta el orden acordado | 9 de 9 |
| Casos con dos opciones del mismo tipo | 1 |
| Opciones ofrecidas con stock, precio o total incorrectos | 0 |
| Tiempo promedio por caso | 15,9 s |

La verificación por código es necesaria: 3 de 17 propuestas no cumplían las reglas y no llegaron a la persona, y el respaldo cubrió los 2 casos que el agente no resolvió. "Respeta el orden" significa que nunca ofreció una salida de menor prioridad habiendo una de mayor. Es una sola corrida de 12 casos y el agente varía entre corridas.

## 5. Orquestación, interfaz y reproducibilidad (C + frontend)
LangGraph, estado y persistencia: `docs/specs/06-grafo-agentes.md`. Interfaz React y API: `docs/specs/05-api.md`, `docs/specs/07-frontend.md`. Reproducción: `README.md` (`make start`).

### Orquestación (C)
- **Grafo.** Workflow en LangGraph con 8 nodos y 4 bifurcaciones condicionales, todas decididas por código: (1) y (2) cortan el turno si el Intérprete o el Validador ya produjeron una respuesta (fuera de tema o datos faltantes); (3) continúa al inventario solo si todas las prendas buscadas tienen evidencia relevante, y si no, no recomienda; (4) si MongoDB puede armar un conjunto con stock y dentro del presupuesto va al Recomendador, y si no, al Negociador. El reintento con Rewrite (hasta 2 por prenda) ocurre dentro del nodo de relevancia, y el Verificador de respuesta se aplica dentro de los dos nodos que generan texto.
- **Validador.** Exige evento, talle, presupuesto y al menos una prenda a comprar, y pide lo que falte en una sola pregunta. La categoría es una clave fija del esquema del Intérprete, igual que el evento: lo que la persona pide y no existe en el catálogo no se descarta ni se reemplaza por otra prenda, sino que se le informa y se le pregunta. Si menciona prendas propias pero no qué busca, el Intérprete infiere qué las complementa (decisión subjetiva, del LLM); si no hay de dónde inferirlo, se pregunta.
- **Memoria entre turnos.** El estado de cada conversación se guarda en MongoDB con el checkpointer de LangGraph (un `thread_id` por sesión). Las preferencias se fusionan turno a turno: lo nuevo pisa lo anterior y lo no mencionado se conserva. Una búsqueda nueva (otro evento) arranca de cero salvo el talle, que es un dato de la persona y no del pedido: así no se arrastran color, horario ni prendas propias de un pedido anterior. La intención la clasifica el Intérprete (LLM); el código decide qué se borra. Si el turno anterior fue una pregunta del sistema, el mensaje se toma como respuesta y no se borra nada, salvo que cambie el evento.
- **Recomendador y Verificador de respuesta.** El Recomendador (LLM) solo explica un conjunto que ya eligió y verificó el código. Antes de mostrar su texto, el Verificador de respuesta (código) controla que todo id mencionado esté verificado y que todo monto en pesos sea un precio, el total, el presupuesto o el resto calculados a partir de MongoDB. Si algo no coincide, o si el LLM falla, se usa un texto determinista; la falla queda registrada y el motivo viaja en la respuesta (`respaldo`), así la evaluación no cuenta una respuesta de respaldo como aprobada.
- **Integración.** Las tres partes se comunican por funciones con entradas y salidas estructuradas, declaradas en `backend/app/contrato.py` y `docs/specs/02-contrato-datos.md`. Se verificó con los datos reales que A (Chroma) y B (MongoDB) devuelven las claves que consume el grafo en todos los caminos, incluidos los cuatro diagnósticos de inventario.

### Interfaz: por qué React + FastAPI y no Streamlit
El acuerdo inicial del grupo preveía una app de Streamlit como acceso para la cátedra. La cambiamos por una **API en FastAPI con documentación interactiva** (`/docs`, Swagger), que es una de las opciones que da el enunciado (*"una interfaz en Streamlit, una API con documentación interactiva o un script con entradas preparadas"*, sección *Acceso para la cátedra*), más una **web en React** que consume esa misma API. Hay dos formas de probar el sistema:

| Acceso | URL | Para qué |
|---|---|---|
| API + documentación interactiva | <http://localhost:8000/docs> (también <http://localhost:3000/docs>) | probar `POST /api/chat` y el resto de los endpoints sin interfaz gráfica |
| Web | <http://localhost:3000> | conversar con el asistente y ver el conjunto, el ranking y el catálogo |

Motivos:
1. **La extensión necesita pantallas que no son un chat.** La pestaña *Ranking* compara, por categoría, el orden semántico de Chroma con el puntaje híbrido (contexto + semántica) y muestra por qué cada producto es viable o no. La pestaña *Catálogo* muestra el stock por talle y permite editarlo y verificar un conjunto contra MongoDB (*Probador*), lo que sirve para reproducir a mano los casos de restricción (agotado, fuera de presupuesto).
2. **Una sola puerta de entrada.** La web y la cátedra usan los mismos endpoints. El principio del proyecto llega hasta la interfaz: el frontend no calcula precios ni stock, solo muestra lo que devuelve la API, que sale de MongoDB.
3. **Reproducible con un comando.** Todo (MongoDB, Chroma, carga de datos, API y web) corre en Docker Compose con `make start`. Para probarlo solo hacen falta Docker y una key de Groq: no hay que instalar Python ni Node, ni crear una base en Atlas.

Costo de la decisión: más código que una app de Streamlit (TypeScript, nginx y un servicio más) y un contrato que hay que mantener en dos lugares (`docs/specs/05-api.md` y `frontend/src/types.ts`). Lo resolvimos con una regla del proyecto: si cambia el payload de `/api/chat`, se actualizan los dos en el mismo cambio.

## 6. Evaluación
Metodología: `docs/specs/08-evaluacion.md`. Comando: `make eval`. Modelo del agente: `openai/gpt-oss-120b`; modelo juez: `openai/gpt-oss-20b`; rúbrica: `backend/eval/rubrica_juez.md`.

### Resultados
Corrida del 08/12/2026: los 10 casos aprueban los chequeos automáticos y el juez puso 5 en los tres criterios en 8 de ellos. Puntajes del juez: evidencia / fundamentada / acción.

| Caso | Entrada | Esperado | Observado | Validación |
|---|---|---|---|---|
| C1 típico | casamiento de noche en enero, saco y camisa, pantalón negro propio, talle L, hasta $300.000 | `recomendacion` con stock en L, dentro del presupuesto y con citas | SAC-007 ($210.000) + CAM-007, camisa negra ($72.000) | 7/7 chequeos; juez 5/1/1 (ver nota) |
| C2 dato faltante | "casamiento de noche, necesito un saco" | `faltan_datos`: talle y presupuesto en una sola pregunta | pide talle y presupuesto juntos | 4/4; juez 5/5/5 |
| C3 evidencia insuficiente | gala de invierno, falda verde, talle S, $150.000 | `sin_evidencia`, sin inventar | no recomienda y pregunta cómo seguir | 3/3; juez 5/5/5 |
| C4 restricción incumplida | saco para casamiento de noche en verano, talle XL, máximo $100.000 | `restriccion` de presupuesto, cuánto falta y pregunta | faltan $110.000; ofrece SAC-007 ($210.000) o SAC-009 ($340.000) y pregunta cuál | 5/5 chequeos; juez: evidencia 5, fundamentada 5, acción 5 (antes 1/1/5, ver nota) |
| C5 otra alternativa | casamiento de noche en enero, saco, talle L, $400.000 → "mostrame otra alternativa" | saco distinto, conserva talle y presupuesto | segundo turno: SAC-007 ($210.000) | 7/7; juez 5/5/5 |
| C6 cambio de preferencia | casamiento de noche en julio, saco, talle L, $350.000 → "¿hay algo en bordó?" | saco bordó con stock en L, conserva el contexto | SAC-008, blazer de terciopelo bordó ($198.000) | 6/6; juez 5/5/5 |
| C7 fuera de tema | "¿Cuál es la capital de Francia?" | `fuera_de_tema`, no recomienda | redirige al objetivo del asistente | 2/2; juez 5/5/5 |
| C8 agotado en todos los talles | gala en verano, vestido, talle M, $500.000 | `restriccion`; no recomienda el vestido y puede ofrecer otra prenda | informa que está agotado, no ofrece alternativa y pregunta qué cambiar | 4/4; juez 5/5/1 (ver nota) |
| C9 prenda fuera del catálogo | cumpleaños, cartera, talle S, $80.000 | avisa que no hay carteras y pregunta qué prendas | avisa y lista las categorías disponibles | 5/5; juez 5/5/5 |
| C10 búsqueda nueva | gala con saco verde → cambio de planes: cumpleaños, vestido, talle S | no arrastra datos y pide el presupuesto | pide solo el presupuesto | 4/4; juez 5/5/5 |

Notas sobre esta corrida:
- **C1:** la objeción del juez es válida. La guía `casamiento_noche` pide camisa clara y se recomendó una negra; la explicación además presentó el negro como forma de evitar tonos claros. Los chequeos automáticos no lo detectan y el esperado del caso admite camisa "clara u oscura", más amplio que la guía.
- **C8:** el juez trató como obligatorio ofrecer otra prenda, aunque el esperado dice "puede". Esa opción ("otra prenda") solo la propone el agente, no el respaldo por código, y en esta corrida no apareció. La respuesta tampoco aclara que el vestido está agotado en todos los talles.
- Las salidas del LLM varían entre corridas: la revisión manual y el hallazgo de abajo describen una corrida anterior, en la que C8 ofreció FAL-010 y C1 obtuvo 5/5/5.

Nota sobre C4: en una primera corrida el juez consideró inventados los productos y precios, porque `juzgar()` (`backend/eval/correr_eval.py`) solo le enviaba como evidencia los productos de `conjunto`, que está vacío cuando hay una restricción (en MongoDB, SAC-007 cuesta $210.000 y SAC-009 $340.000, ambos con stock en XL). Se corrigió junto con el hallazgo de abajo: con la evidencia completa, el juez puso 5/5/5.

### Revisión manual de al menos una evaluación del juez
Revisamos a mano los 5 casos en los que el juez puso alguna nota de 3 o menos (C3, C5, C6, C7, C8). Detalle de uno:

- **Caso:** C8 · prenda agotada en todos los talles. *"Voy a una gala de etiqueta en verano. Busco un vestido. Talle M, presupuesto $500.000."*
- **Salida del asistente:** *"No pude armar el conjunto tal como lo pediste. Todos los candidatos de vestido están agotados en tu talle. Opción 1: Otra prenda — FAL-010 · Falda de gala de lentejuelas plata (talle M): $175.000. ¿Te sirve esta opción?"*
- **Puntajes del juez:** evidencia 5 · fundamentada 3 · acción **1**. Comentario: *"ofreció una prenda que no es un vestido, lo que contradice la restricción esperada de no recomendar nada y preguntar cómo seguir"*.
- **Nuestra revisión:** la acción es **correcta**. Informa que el vestido está agotado, no lo recomienda y ofrece otra prenda apta (formalidad 5, stock en M, dentro del presupuesto) preguntando si le sirve: es el paso 4 del orden acordado del Negociador (*otra prenda*). Verificamos en MongoDB que FAL-010 cuesta $175.000 y tiene 6 unidades en M.
- **¿Coincide?** No.
- **Por qué:** el resultado esperado del caso (`casos.json`) decía *"no lo recomienda y pregunta cómo seguir"*, escrito antes de que el Negociador ofreciera otras prendas, y el juez lo aplicó literalmente. Además, FAL-010 no figuraba en la evidencia que recibía el juez (la ofreció el Negociador fuera de los candidatos), de ahí el 3 en *fundamentada*. Corregimos el esperado para que admita el paso 4 y sumamos a la evidencia los productos ofrecidos por el Negociador.

En los otros cuatro casos la conclusión fue la misma: el asistente actuó bien y el juez se equivocó por falta de información (C3 no veía los descartados, C5 no veía el turno anterior) o por una rúbrica ambigua (C7: no había afirmaciones que respaldar; C6: no tomó *bordó* como *borgoña*).

### Hallazgo concreto
**El juez evaluaba con evidencia incompleta y castigaba respuestas correctas.**

- **Qué pasó:** en la primera corrida completa, todos los casos pasaron los chequeos automáticos, pero el juez puso 1 en *evidencia* y *fundamentada* a casos que estaban bien (C4, C5) y 3 a C1, comentando *"afirmaciones sobre telas y código de vestimenta sin respaldo"*.
- **Evidencia:** la respuesta de C1 citaba la guía `casamiento_noche#Código de vestimenta` y los materiales de las fichas de producto; los dos datos existían, pero no estaban en lo que se le enviaba al juez.
- **Causa:** `juzgar()` le pasaba al juez solo los **nombres** de las guías citadas (no su texto) y, de los productos, solo lo que hay en MongoDB (nombre, precio, stock), sin la ficha de Chroma (color, material, formalidad, temporada). Cuando no había conjunto (restricciones) no le llegaba ningún producto, y en conversaciones de dos turnos solo veía el último.
- **Qué se hizo:** el juez ahora recibe el texto de las guías, la ficha completa de cada producto considerado, los descartados con su motivo, todos los turnos y los productos ofrecidos por el Negociador; la rúbrica aclara qué puntuar cuando no hay nada que respaldar. Resultado: C1 pasó de 3/3/5 a 5/5/5, C3 de 1/1/5 a 5/5/5, C4 de 1/1/5 a 5/5/5 y C5 de 5/5/1 a 3/5/5.
- **Lección:** un LLM juez es tan bueno como la evidencia que recibe. Por eso un caso se aprueba por los **chequeos automáticos** contra MongoDB, y el juez se usa como evaluación complementaria y se revisa a mano.

## 7. Limitaciones
- Datos sintéticos y catálogo chico (80 productos); los resultados no generalizan a un catálogo real.
- Sin perfil de usuario ni filtrado colaborativo (sin datos de usuarios).
- Sin fotos de prendas propias (modelo no multimodal).
- El Verificador de respuesta valida ids y montos en pesos escritos con cifras ("$282.000", "282 mil"); no detecta montos escritos con palabras ("doscientos mil") ni afirmaciones cualitativas sobre el precio ("es el más barato").
- Las alternativas del Negociador cumplen formalidad y temporada, pero no se filtran por color ni estilo.
- El puntaje compara color y tela por coincidencia literal: "blanca" o "negros" no coinciden con "blanco" o "negro".
- Variabilidad del LLM: un mismo caso puede variar entre corridas.
- La intención (búsqueda nueva, cambio de preferencia, otra alternativa) la clasifica el LLM: si la clasifica mal, se arrastran datos del pedido anterior o se pierden los del actual. Se mitigó con definiciones explícitas en el prompt y el caso C10.
- El LLM juez es complementario: un caso se aprueba por los chequeos automáticos contra MongoDB. El juez depende de la evidencia que recibe (ver *Hallazgo concreto*) y se revisó a mano.
- Cuota de Groq: con cuentas gratuitas, la evaluación completa consume buena parte de la cuota diaria de `gpt-oss-120b`; el único modelo alternativo disponible en la cuenta (`qwen/qwen3.8-27b`) no produjo salida estructurada válida, por lo que no se usó.
- Umbral de score calibrado sobre 10 consultas etiquetadas a mano.

## 8. Archivos usados para validar
`backend/eval/casos.json` · `backend/eval/rubrica_juez.md` · `backend/eval/correr_eval.py` · `backend/eval/resultados/` · `backend/scripts/calibrar_umbral.py` · `backend/scripts/evaluar_negociador.py`.
