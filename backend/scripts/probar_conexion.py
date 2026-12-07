"""(C) Chequea que Groq, MongoDB, Chroma y el modelo de embeddings respondan."""
from app import config, inventario, rag
from app.llm import embed, get_llm


def paso(nombre, fn):
    try:
        print(f"OK   {nombre}: {fn()}")
        return True
    except Exception as e:
        print(f"FALLA {nombre}: {type(e).__name__}: {str(e)[:150]}")
        return False


if __name__ == "__main__":
    r = [
        paso("Groq", lambda: get_llm().invoke("Respondé solo: ok").content.strip()[:40]),
        paso("MongoDB", lambda: inventario.cliente().admin.command("ping") and f"{config.MONGODB_DB}.productos = {inventario.productos().count_documents({})}"),
        paso("Chroma", lambda: rag.conteos()),
        paso("Embeddings", lambda: f"dim {len(embed(['hola'])[0])} · {config.EMBEDDING_MODEL}"),
    ]
    raise SystemExit(0 if all(r) else 1)
