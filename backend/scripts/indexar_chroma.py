"""(A) Indexa descripciones de productos y guías de estilo en Chroma (distancia coseno)."""
import json

from app import config, rag


def main() -> int:
    productos = json.loads((config.DATA_DIR / "productos.json").read_text(encoding="utf-8"))
    n_p = rag.indexar_productos(productos)
    n_g = rag.indexar_guias(config.DATA_DIR / "guias")
    print(f"Chroma · productos: {n_p} fichas · guias: {n_g} chunks · modelo: {config.EMBEDDING_MODEL}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
