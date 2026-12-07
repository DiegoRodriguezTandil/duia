# 09 · Infraestructura y arranque

## Servicios (`docker-compose.yml`)
| Servicio | Imagen | Puerto host | Notas |
|---|---|---|---|
| `mongo` | `mongo:7` | 27017 | volumen `mongo_data`; healthcheck con `mongosh` |
| `chroma` | build `chroma.Dockerfile` | 8001 | servidor `chroma run` con **la misma versión** que el cliente (`chromadb==1.5.9` en `backend/pyproject.toml` y `CHROMA_VERSION` en el Dockerfile); volumen `chroma_data` |
| `seed` | build `backend/` | — | one-shot e idempotente: `scripts.seed` → Mongo + Chroma; `restart: "no"` |
| `backend` | build `backend/` | 8000 | FastAPI; arranca cuando `seed` terminó bien |
| `frontend` | build `frontend/` | 3000 | nginx; proxy `/api`, `/docs` al backend |

`MONGODB_URI` del `.env` apunta a `localhost` (desarrollo); compose lo reemplaza por `mongodb://mongo:27017` en los contenedores. `data/` se monta de solo lectura en `/data`.

## Imagen del backend
Python 3.12-slim, `uv`; **torch CPU** instalado primero desde el índice de PyTorch (evita ~2 GB de CUDA); el modelo de embeddings se descarga **durante el build**, así el arranque no depende de HuggingFace. Primer build: varios minutos.

## Arranque
```bash
cp .env.example .env     # completar GROQ_API_KEY
make start               # web :3000 · API :8000/docs
make conexion            # diagnóstico
make eval                # evaluación
make reset               # empezar de cero (borra datos)
```

## Problemas frecuentes
| Síntoma | Causa probable | Solución |
|---|---|---|
| `make start` dice "Falta GROQ_API_KEY" | `.env` sin clave | completarla |
| `seed` falla en Chroma | versión servidor ≠ cliente | alinear `CHROMA_VERSION` y `pyproject.toml`; `make reset && make start` |
| Backend `/api/health` → `groq_api_key: false` | `.env` no se leyó | reiniciar: `docker compose up -d backend` |
| 503 en `/api/chat` con `RateLimitError` | límite gratuito de Groq (`gpt-oss-120b`: 8000 tokens/min) | el cliente reintenta solo (`max_retries=6` en `llm.py`); si persiste, esperar un minuto; cada integrante usa su propia key |
| Resultados vacíos en el chat | umbral alto para tus embeddings | `make umbral` y ajustar `UMBRAL_SCORE` en `.env` |
| Cambié `data/` y no se ve | falta recargar | `make seed` |

## Atlas (entrega a la cátedra)
Un cluster (`tp6grupo4`), usuario `catedra_tp6` con `readWrite` solo sobre `outfits_tp`, IP `0.0.0.0/0`, URI por privado. Para usarlo: `MONGODB_URI=mongodb+srv://…` en `.env`, y quitar `MONGODB_URI` del bloque `environment` de compose y el servicio `mongo`.
