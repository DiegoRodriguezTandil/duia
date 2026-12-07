# Hilván · TP6. Un comando levanta toda la plataforma: `make start`
.DEFAULT_GOAL := help
COMPOSE := docker compose

help:  ## Muestra esta ayuda
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

.env:
	@cp .env.example .env && echo ">> Creé .env desde .env.example: completá GROQ_API_KEY y volvé a correr make start" && exit 1

check-key: .env
	@grep -Eq '^GROQ_API_KEY=.+' .env || (echo ">> Falta GROQ_API_KEY en .env (gratis en console.groq.com)"; exit 1)

start: check-key  ## Construye y levanta TODO (MongoDB, Chroma, carga de datos, API, web)
	$(COMPOSE) up -d --build
	@$(MAKE) --no-print-directory wait
	@echo ""
	@echo "  Web        http://localhost:3000"
	@echo "  API docs   http://localhost:8000/docs"
	@echo "  Salud      http://localhost:8000/api/health"

wait:
	@echo ">> Esperando al backend…"
	@for i in $$(seq 1 90); do curl -sf http://localhost:8000/api/health >/dev/null && exit 0; sleep 2; done; \
	 echo "El backend no respondió. Mirá: make logs"; exit 1

stop:  ## Detiene los contenedores (conserva los datos)
	$(COMPOSE) stop

down:  ## Baja el stack (conserva volúmenes)
	$(COMPOSE) down

reset:  ## Baja el stack y BORRA volúmenes (Mongo y Chroma quedan vacíos)
	$(COMPOSE) down -v

seed:  ## Recarga productos.json y guías en MongoDB y Chroma (tras editar data/)
	$(COMPOSE) run --rm seed

logs:  ## Sigue los logs del backend
	$(COMPOSE) logs -f backend

ps:  ## Estado de los servicios
	$(COMPOSE) ps

conexion:  ## Chequea Groq, MongoDB, Chroma y embeddings
	$(COMPOSE) exec backend python -m scripts.probar_conexion

eval:  ## Corre los 10 casos de evaluación (checks automáticos + LLM juez)
	$(COMPOSE) exec backend python -m eval.correr_eval
	@echo ">> backend/eval/resultados/resultados.md"

umbral:  ## Recall@k, MRR y calibración del umbral de score
	$(COMPOSE) exec backend python -m scripts.calibrar_umbral

# ---- Desarrollo local (sin contenedores para backend/frontend; solo bases en Docker)
dev-bases:  ## Levanta solo MongoDB y Chroma
	$(COMPOSE) up -d mongo chroma

dev-backend:  ## Backend con recarga (requiere: cd backend && uv sync, y make dev-bases)
	cd backend && CHROMA_HOST=localhost CHROMA_PORT=8001 DATA_DIR=../data uv run uvicorn app.api:app --reload --port 8000

dev-seed:  ## Carga de datos contra las bases locales
	cd backend && CHROMA_HOST=localhost CHROMA_PORT=8001 DATA_DIR=../data uv run python -m scripts.seed

dev-frontend:  ## Frontend con Vite en http://localhost:5173
	cd frontend && npm install && npm run dev

.PHONY: help start wait stop down reset seed logs ps conexion eval umbral dev-bases dev-backend dev-seed dev-frontend check-key
