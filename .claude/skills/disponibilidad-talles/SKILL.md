---
name: disponibilidad-talles
description: Consultar la disponibilidad de stock por talle del catálogo de Hilván (MongoDB, base outfits_tp, colección productos) usando el MCP de MongoDB en solo lectura. Usar cuando pregunten qué talles hay, qué productos están agotados, qué talles están peor cubiertos, o pidan un reporte de disponibilidad o fairness por talle. No usar para modificar stock ni para preguntas sobre el código del chatbot.
---
# Disponibilidad por talle

Los números del reporte salen **solo** de resultados de herramientas del MCP `mongodb`. Si un dato no vino de una consulta, no se escribe.

## Datos
- Base `outfits_tp`, colección `productos`. No consultar otras colecciones (las de checkpoints guardan conversaciones).
- Documento: `{_id, nombre, categoria, precio, stock: {XS, S, M, L, XL}}`.
- Talles válidos: XS, S, M, L, XL. Categorías: blusa, camisa, corbata, falda, pantalon, saco, vestido, zapatos.

## Pasos
1. **Comprobar acceso:** `count` sobre `outfits_tp.productos`. Si falla o da 0, decir que Mongo no está levantado (`make start`) y parar.
2. **Unidades y productos con stock por categoría y talle:** `aggregate` con
   ```json
   [
     {"$project": {"categoria": 1, "s": {"$objectToArray": "$stock"}}},
     {"$unwind": "$s"},
     {"$group": {"_id": {"categoria": "$categoria", "talle": "$s.k"},
                 "unidades": {"$sum": "$s.v"},
                 "productos_con_stock": {"$sum": {"$cond": [{"$gt": ["$s.v", 0]}, 1, 0]}}}},
     {"$sort": {"_id.categoria": 1, "_id.talle": 1}}
   ]
   ```
3. **Productos agotados en todos los talles:**
   ```json
   [
     {"$project": {"nombre": 1, "categoria": 1,
                   "total": {"$sum": {"$map": {"input": {"$objectToArray": "$stock"}, "in": "$$this.v"}}}}},
     {"$match": {"total": 0}}
   ]
   ```
4. **Productos con stock en 2 talles o menos (cobertura pobre):**
   ```json
   [
     {"$project": {"nombre": 1, "categoria": 1,
                   "talles": {"$map": {"input": {"$filter": {"input": {"$objectToArray": "$stock"}, "cond": {"$gt": ["$$this.v", 0]}}}, "in": "$$this.k"}}}},
     {"$match": {"$expr": {"$and": [{"$gt": [{"$size": "$talles"}, 0]}, {"$lte": [{"$size": "$talles"}, 2]}]}}}
   ]
   ```
5. Si la pregunta es puntual (un producto, una categoría o un talle), correr solo la consulta necesaria con un `$match` al inicio y responder en una o dos líneas.
6. Para el reporte completo, completar la plantilla de abajo.

## Plantilla del reporte
```
## Disponibilidad por talle — <fecha>
Productos consultados: <n>

### Matriz categoría × talle (productos con stock / unidades)
| categoría | XS | S | M | L | XL |
|---|---|---|---|---|---|

### Talles peor cubiertos
<por categoría, el talle con menos productos con stock; marcar los que tienen 0>

### Agotados en todos los talles
<id — nombre (categoría)> o "ninguno"

### Cobertura pobre (≤ 2 talles)
<id — nombre: talles con stock>

### Consultas usadas
<herramienta y pipeline de cada paso>
```

## Reglas
- Solo lectura. Si piden cambiar stock, explicar que esta skill no escribe.
- No estimar ni redondear: copiar los valores que devolvió la consulta.
- Incluir siempre la sección "Consultas usadas" para que se pueda verificar con `mongosh`.
