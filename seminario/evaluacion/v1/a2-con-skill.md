## Disponibilidad por talle — 2026-12-15
Productos consultados: 80

### Matriz categoría × talle (productos con stock / unidades)
| categoría | XS | S | M | L | XL |
|---|---|---|---|---|---|
| blusa | 10 / 14 | 9 / 20 | 9 / 32 | 9 / 34 | 8 / 11 |
| camisa | 8 / 13 | 6 / 18 | 8 / 33 | 8 / 25 | 8 / 11 |
| corbata | 9 / 19 | 9 / 29 | 9 / 32 | 6 / 14 | 10 / 21 |
| falda | 9 / 12 | 9 / 21 | 9 / 38 | 7 / 17 | 8 / 13 |
| pantalon | 8 / 12 | 8 / 15 | 8 / 22 | 7 / 23 | 8 / 12 |
| saco | 7 / 10 | 6 / 15 | 5 / 21 | 8 / 22 | 8 / 13 |
| vestido | 6 / 9 | 8 / 23 | 5 / 12 | 7 / 20 | 7 / 11 |
| zapatos | 7 / 12 | 8 / 12 | 7 / 28 | 8 / 20 | 7 / 10 |

### Talles peor cubiertos
Es el talle con menos productos con stock en cada categoría. Ninguna combinación está en 0.

- **saco:** M (5 productos)
- **vestido:** M (5)
- **camisa:** S (6)
- **corbata:** L (6)
- **falda:** L (7)
- **pantalon:** L (7)
- **zapatos:** XS, M y XL (7 cada uno)
- **blusa:** XL (8)

Pocos productos no siempre significa pocas unidades. En saco, M tiene 21 unidades repartidas en solo 5 productos. La combinación con menos unidades es vestido XS, con 9.

### Agotados en todos los talles
- VES-009 — Vestido de gala rojo de seda (vestido)
- ZAP-009 — Zapatos de charol negros (zapatos)

### Cobertura pobre (≤ 2 talles)
- SAC-010 — Smoking azul medianoche: S
- SAC-009 — Smoking negro con solapa de raso: L, XL
- CAM-005 — Camisa de vestir blanca: M, XL
- VES-007 — Vestido largo de satén verde esmeralda: XS, L
- ZAP-006 — Sandalias de taco medio nude: XS, S
- COR-008 — Corbata fina plateada: XS, XL

### Consultas usadas
Todas en solo lectura, sobre `outfits_tp.productos`, con el MCP `mongodb`. Se pueden pegar en `mongosh` después de `use outfits_tp`.

**1. Total de productos** (`count`)
```js
db.productos.countDocuments()
```

**2. Matriz categoría × talle** (`aggregate`)
```js
db.productos.aggregate([
  {"$project": {"categoria": 1, "s": {"$objectToArray": "$stock"}}},
  {"$unwind": "$s"},
  {"$group": {"_id": {"categoria": "$categoria", "talle": "$s.k"},
              "unidades": {"$sum": "$s.v"},
              "productos_con_stock": {"$sum": {"$cond": [{"$gt": ["$s.v", 0]}, 1, 0]}}}},
  {"$sort": {"_id.categoria": 1, "_id.talle": 1}}
])
```

**3. Agotados en todos los talles** (`aggregate`)
```js
db.productos.aggregate([
  {"$project": {"nombre": 1, "categoria": 1,
                "total": {"$sum": {"$map": {"input": {"$objectToArray": "$stock"}, "in": "$$this.v"}}}}},
  {"$match": {"total": 0}}
])
```

**4. Cobertura pobre** (`aggregate`)
```js
db.productos.aggregate([
  {"$project": {"nombre": 1, "categoria": 1,
                "talles": {"$map": {"input": {"$filter": {"input": {"$objectToArray": "$stock"}, "cond": {"$gt": ["$$this.v", 0]}}}, "in": "$$this.k"}}}},
  {"$match": {"$expr": {"$and": [{"$gt": [{"$size": "$talles"}, 0]}, {"$lte": [{"$size": "$talles"}, 2]}]}}}
])
```
