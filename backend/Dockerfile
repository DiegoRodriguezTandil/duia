FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HF_HOME=/opt/hf
WORKDIR /app
RUN pip install --no-cache-dir uv

# torch CPU primero (evita bajar ~2 GB de wheels CUDA), después el resto de dependencias
RUN uv pip install --system torch --index-url https://download.pytorch.org/whl/cpu
COPY pyproject.toml .
RUN uv pip install --system -r pyproject.toml

# El modelo de embeddings queda dentro de la imagen: el arranque no depende de HuggingFace
ARG EMBEDDING_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('${EMBEDDING_MODEL}')"

COPY app app
COPY scripts scripts
COPY eval eval

EXPOSE 8000
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000"]
