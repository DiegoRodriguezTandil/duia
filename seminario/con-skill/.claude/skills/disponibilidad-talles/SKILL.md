---
name: disponibilidad-talles
description: Consultar la disponibilidad de stock por talle del catálogo de Hilván (MongoDB, base outfits_tp, colección productos) y validar si alcanza para el recomendador de conjuntos, usando el MCP de MongoDB en solo lectura. Usar cuando pregunten qué talles hay, qué productos están agotados, qué talles están peor cubiertos, pidan un reporte de disponibilidad o fairness por talle, o quieran saber si el catálogo está listo o para qué eventos, temporadas o talles va a fallar la recomendación. No usar para modificar stock ni para preguntas sobre el código del chatbot.
---
# Disponibilidad por talle

Los números salen **solo** de las herramientas del MCP `mongodb` o del script `cobertura.py`, que lee lo que el MCP exportó. Si un dato no vino de ahí, no se escribe.

Elegir según el pedido:
- **Cuánto stock hay** (talles, agotados, reporte de disponibilidad) → Reporte de stock.
- **Si el catálogo está listo, o qué pedidos van a fallar** → Validación para el recomendador. El reporte de stock no alcanza: un talle puede tener stock y ninguna prenda apta para el evento.

## Datos
- Base `outfits_tp`, colección `productos`. No consultar otras colecciones.
- Documento: `{_id, nombre, categoria, precio, stock: {XS, S, M, L, XL}, metadata: {formalidad, temporada, color, material, ocasiones}}`.
- Talles válidos: XS, S, M, L, XL. Categorías: blusa, camisa, corbata, falda, pantalon, saco, vestido, zapatos.

## Reporte de stock
1. **Comprobar acceso:** `count` sobre `outfits_tp.productos`. Si falla o da 0, decir que Mongo no está levantado (`docker compose up -d --wait` en la raíz del paquete) y parar.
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

## Validación para el recomendador
Las reglas están en `references/reglas.json`: formalidad mínima de cada evento y temporadas neutras. Son las que aplica el recomendador; no reemplazarlas por criterio propio ni por el campo `ocasiones`, que el recomendador no usa para filtrar.

1. **Comprobar acceso** con `count`, igual que en el reporte de stock.
2. **Exportar el catálogo** con `export`: `exportTarget` = `[{"name": "find", "arguments": {"filter": {}}}]` y `jsonExportFormat` = `relaxed`. La respuesta incluye la ruta del archivo. No copiar ni reescribir los datos a mano.
3. **Calcular** enseguida, porque el archivo exportado vence a los pocos minutos:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/cobertura.py" "<ruta del archivo exportado>"
   ```
   Si el archivo todavía no existe, reintentar una vez. Si el script termina con `ERROR`, informar ese error y parar: no calcular la cobertura por otro medio.
4. **Responder** con la plantilla. El veredicto y los números se copian de la salida del script; la interpretación es propia, pero no agrega números.

```
## Validación del catálogo — <fecha>
**Veredicto: <apto | con riesgos | no apto>.** <n> huecos y <n> combinaciones sin alternativa, sobre <n>.

### Qué pedidos van a fallar
| evento | temporada | prendas y talles sin ningún producto |
|---|---|---|
<una fila por cada evento y temporada con huecos>

### Dónde no hay alternativa
<lo mismo, para las combinaciones con un solo producto>

### Qué significa
<2 a 4 frases: qué personas quedan sin recomendación y qué conviene corregir primero>

### Cómo se calculó
<consulta de export, comando y reglas aplicadas>
```

Aclarar siempre que es un **mejor caso**: no considera presupuesto, color ni estilo, y no incluye el evento `otro`, que no tiene formalidad mínima.

## Reglas
- Solo lectura. Si piden cambiar stock, explicar que esta skill no escribe.
- No estimar ni redondear: copiar los valores que devolvió la consulta.
- En el reporte de stock, incluir siempre la sección "Consultas usadas" para que se pueda verificar con `mongosh`.
