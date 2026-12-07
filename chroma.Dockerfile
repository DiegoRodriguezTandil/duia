# Servidor de Chroma construido con la MISMA versión que el cliente del backend (pyproject.toml).
FROM python:3.12-slim
ARG CHROMA_VERSION=1.5.9
RUN pip install --no-cache-dir "chromadb==${CHROMA_VERSION}"
VOLUME /data
EXPOSE 8000
CMD ["chroma", "run", "--host", "0.0.0.0", "--port", "8000", "--path", "/data"]
