---
name: stack-docker
description: Levantar, diagnosticar y reiniciar el stack de Hilván con Docker Compose y Makefile (MongoDB, Chroma, seed, backend, frontend, .env).
---
# Stack con Docker

Leer `docs/specs/09-infra-docker.md`.

## Arranque
```bash
cp .env.example .env        # completar GROQ_API_KEY
make start                  # build + up + espera al backend → :3000 (web) y :8000/docs
```
Orden de dependencias: `mongo`+`chroma` (healthy) → `seed` (completa) → `backend` → `frontend`.

## Diagnóstico
| Comando | Para qué |
|---|---|
| `make ps` / `make logs` | estado y logs del backend |
| `docker compose logs seed` | por qué falló la carga de datos |
| `make conexion` | Groq, Mongo, Chroma y embeddings desde adentro del contenedor |
| `curl localhost:8000/api/health` | resumen (key de Groq, n.º productos, n.º chunks) |
| `curl localhost:8001/api/v2/heartbeat` | Chroma vivo |

## Reglas
- La versión del servidor Chroma = la del cliente (`backend/pyproject.toml` y `chroma.Dockerfile`). Si se cambia una, cambiar la otra.
- `MONGODB_URI` en `.env` es para desarrollo local; en contenedores lo pisa compose. No poner credenciales en `docker-compose.yml`.
- `.env` está en `.gitignore`. Nunca commitearlo; cada integrante usa su key de Groq.
- El modelo de embeddings se hornea en la imagen (build): no se descarga al arrancar.
- `make reset` borra volúmenes: perder conversaciones y datos cargados (se regeneran con el seed).

## Cambios frecuentes
- Editar `data/` → `make seed`.
- Cambiar código del backend → `docker compose up -d --build backend` (o trabajar con `make dev-*`).
- Usar Atlas: ver sección "Atlas" del spec 09.
