"""LLM y embeddings (C)."""
from functools import lru_cache

from . import config


@lru_cache(maxsize=4)
def get_llm(model: str | None = None, temperature: float = 0.0):
    from langchain_groq import ChatGroq

    if not config.GROQ_API_KEY:
        raise RuntimeError("Falta GROQ_API_KEY en el .env")
    return ChatGroq(
        model=model or config.GROQ_MODEL,
        temperature=temperature,
        api_key=config.GROQ_API_KEY,
        max_retries=6,  
    )


@lru_cache(maxsize=1)
def _modelo_embeddings():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(config.EMBEDDING_MODEL)


def embed(textos: list[str]) -> list[list[float]]:
    """Embeddings normalizados (el coseno queda equivalente al producto interno)."""
    vecs = _modelo_embeddings().encode(textos, normalize_embeddings=True, show_progress_bar=False)
    return [v.tolist() for v in vecs]


def invocar_estructurado(esquema, sistema: str, usuario: str, modelo: str | None = None):
    """Paso LLM = prompt + salida estructurada (Pydantic); el código decide qué sigue.

    Usa with_structured_output(json_schema); si el modo falla, reintenta con tool calling.
    """
    from langchain_core.messages import HumanMessage, SystemMessage

    mensajes = [SystemMessage(content=sistema), HumanMessage(content=usuario)]
    llm = get_llm(modelo)
    try:
        return llm.with_structured_output(esquema, method="json_schema").invoke(mensajes)
    except Exception:
        return llm.with_structured_output(esquema, method="function_calling").invoke(mensajes)
