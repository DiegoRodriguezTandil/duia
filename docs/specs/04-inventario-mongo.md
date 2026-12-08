# 04 · Inventario y base documental (MongoDB) — responsable: B

MongoDB responde **qué se puede comprar**: precio, stock por talle. Nunca lo decide el LLM.

## Operaciones concretas
| Operación | Función | Consulta |
|---|---|---|
| Verificar candidatos | `verificar_inventario(ids, talle)` | `find({_id: {$in: ids}})` |
| Ficha completa | `consultar_producto(id)` | `find_one({_id})` — tool `consultar_inventario` |
| Alternativas | `buscar_en_stock(cat, talle, precio_max, ids_permitidos)` | `find({categoria, "stock.M": {$gt: 0}, precio: {$lte}, _id: {$in}}).sort(precio)` — tool `buscar_alternativas` |
| Listar catálogo | `listar_catalogo(cat, talle, con_stock, precio_max)` | `find({categoria, "stock.M": {$gt: 0}, precio: {$lte}})` — `GET /api/catalogo` |
| Verificar un conjunto a mano | `verificar_conjunto(ids, talle, presupuesto)` | reutiliza `verificar_inventario` — `POST /api/conjuntos/verificar` |
| Escenarios de prueba | `ajustar_stock(id, talle, cantidad)` | `update_one({_id}, {$set: {"stock.M": n}})` — `PUT /api/productos/{id}/stock` (apagable con `PERMITIR_EDITAR_STOCK=0`) |
| Estado de conversación | checkpointer `MongoDBSaver` | colecciones `conversaciones` / `conversaciones_writes` |
| Carga | `scripts/cargar_mongo.py` | `replace_one(..., upsert=True)` + índice `(categoria, precio)` |

## `armar_conjuntos`
Entrada: solo candidatos **relevantes** (aprobados por Check Relevance), verificados. Salida: hasta 3 conjuntos viables o un `diagnostico`.
1. Para cada categoría buscada: sin candidatos → `sin_candidatos`; todos sin stock en el talle → `stock` (con `otros_talles`).
2. Producto cartesiano de los 5 mejores con stock por categoría; se queda con los que **suman ≤ presupuesto** (solo cuentan prendas del catálogo; las propias son gratis).
3. Ninguno entra → `presupuesto` con `falta` = (suma mínima) − presupuesto.

## Puntaje de compatibilidad (extensión)
`contexto = 0.30·formalidad + 0.20·temporada + 0.20·disponibilidad + 0.15·precio + 0.15·detalles`, todo en [0,1] y explicable sin LLM.
`híbrido = 0.6·contexto + 0.4·semántica`. Se compara con el orden semántico puro (pestaña Ranking; `pos_semantica → pos_hibrido`).

Fairness por talle (cobertura): se puede calcular sobre `productos.json` — fracción de categorías con ≥1 producto con stock en cada talle y precio medio del más barato. Es un análisis **del catálogo** (no hay atributos de personas). Resultados en `INFORME.md` §4; hay que recalcularlos si cambia el catálogo.

## Negociador (agente)
Orden: 1) mismo producto en otro talle · 2) otro producto dentro del presupuesto · 3) subir presupuesto diciendo cuánto · 4) otra prenda. Hasta 2 opciones; siempre termina preguntando.

- **Dónde busca:** en todo el catálogo apto para el evento (`ids_aptos`: formalidad mínima y temporada, según la metadata de Chroma), no solo entre los candidatos que fallaron. Estas alternativas no pasan por el criterio blando (color, estilo).
- **Quién escribe qué:** el agente (`create_agent`) devuelve una `Propuesta` estructurada (tipo + id y talle por categoría). `validar_opcion` la verifica contra Mongo (id apto, stock en el talle, presupuesto según el tipo) y calcula el total; `redactar` escribe el texto. El LLM no escribe precios, stock ni totales.
- **Respaldo:** si el agente falla o no deja opciones válidas, `opciones_de_respaldo` las genera por código (no genera `otra_prenda`). Si tampoco hay ninguna, se informa en qué otros talles existe el producto, cuando corresponde.
- `_fallback_negociacion` (`grafo.py`) queda solo para errores de infraestructura.

## Conexión
`MONGODB_URI` / `MONGODB_DB` del `.env`. Docker: `mongodb://mongo:27017`. Atlas: URI `mongodb+srv://…` y habilitar IP en Network Access; usuario `catedra_tp6` con `readWrite` solo sobre `outfits_tp`.
