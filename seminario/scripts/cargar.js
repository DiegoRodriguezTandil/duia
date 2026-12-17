// Se ejecuta una sola vez, al crear el contenedor. Carga data/productos.json en outfits_tp.productos.
const productos = JSON.parse(require("fs").readFileSync("/datos/productos.json", "utf8"));
db.getSiblingDB("outfits_tp").productos.insertMany(
  productos.map((p) => ({ _id: p.id, nombre: p.nombre, categoria: p.categoria, precio: p.precio, stock: p.stock, metadata: p.metadata }))
);
