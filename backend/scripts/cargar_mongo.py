"""(B) Sube precio y stock de data/productos.json a MongoDB. Idempotente (upsert por _id)."""
import json

from pymongo import ASCENDING

from app import config, inventario


def main() -> int:
    productos = json.loads((config.DATA_DIR / "productos.json").read_text(encoding="utf-8"))
    col = inventario.productos()
    for p in productos:
        col.replace_one(
            {"_id": p["id"]},
            {"_id": p["id"], "nombre": p["nombre"], "categoria": p["categoria"], "precio": p["precio"], "stock": p["stock"]},
            upsert=True,
        )
    col.create_index([("categoria", ASCENDING), ("precio", ASCENDING)])
    # Elimina productos que ya no están en el archivo fuente
    col.delete_many({"_id": {"$nin": [p["id"] for p in productos]}})
    print(f"MongoDB · {config.MONGODB_DB}.productos: {col.count_documents({})} documentos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
