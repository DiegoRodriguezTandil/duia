# 00 · Visión y alcance

## Problema
Una persona busca un conjunto para una fiesta. Sabe a qué evento va y tiene algunas prendas, pero no sabe qué comprar ni si lo que le gusta está disponible en su talle y presupuesto.

## Usuarios
- **Invitado/a a un evento** que compra en la tienda ficticia *Hilván*.
- **Cátedra** (evaluación): necesita probar el flujo completo, un caso exitoso y uno problemático, y verificar cada dato.

## Qué hace (requisitos del enunciado, Tema 2)
| # | Requisito | Dónde se resuelve |
|---|---|---|
| 1 | Identificar preferencias y restricciones; mantener contexto ante "otra alternativa" o cambios | Intérprete + `fusionar()` + checkpointer Mongo |
| 2 | Recuperar candidatos con RAG (fichas y guías) | Chroma · Estilista · Check Relevance |
| 3 | Verificar talle/stock/precio en base estructurada; si no hay combinación, identificar la restricción y preguntar | MongoDB · `armar_conjuntos` · Negociador |
| 4 | Recomendación verificable: propias vs catálogo, id, talle, precio, explicación | Recomendador + UI "Conjunto" |
| Ext. | Puntaje de compatibilidad y comparación contra orden semántico | `puntaje_contexto/hibrido` + UI "Ranking" |

## Fuera de alcance
- Compra real, carrito, pagos (la UI no tiene botón de compra).
- Perfil de usuario y filtrado colaborativo (no hay datos de usuarios; el prototipo los mostraba como simulados).
- Subir fotos de prendas propias (el modelo no es multimodal).
- Tests unitarios (acuerdo del grupo). Sí: evaluación de ≥5 casos.
- Análisis de fairness por subgrupo: los datos no incluyen atributos de personas; se puede analizar cobertura por talle del catálogo (ver `08-evaluacion.md`).

## Criterios de éxito
1. Los 10 casos de `backend/eval/casos.json` pasan los checks automáticos.
2. Ningún precio, talle o stock mostrado difiere de MongoDB.
3. `make start` levanta todo desde una copia limpia con solo `GROQ_API_KEY`.
4. Cada integrante puede defender su parte (RAG / inventario / orquestación; el frontend es del integrante que lo construyó).
