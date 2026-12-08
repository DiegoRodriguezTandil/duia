# Hilván · Asistente conversacional de vestuario

TP grupal · Módulo 6 · *Aplicaciones con agentes, LLMs y RAG* · Tema 2 · Diplomatura en IA (2026).

Una persona cuenta a qué fiesta va, qué prendas ya tiene, su talle y su presupuesto. El asistente combina **RAG** (fichas de producto y guías de estilo en Chroma), **verificación de talle, stock y precio** (MongoDB) y un **workflow agéntico** (LangGraph + Groq) para proponer un conjunto verificable, o decir qué restricción lo impide y preguntar qué cambio aceptaría.

> Principio rector: **los LLM deciden lo subjetivo; el código verifica lo objetivo.** Precio, talle y stock salen solo de MongoDB.

## Inicio rápido (desde una copia limpia)

Requisitos: Docker con Compose v2, `make`, y una API key de Groq (gratis en <https://console.groq.com>).

```bash
cp .env.example .env        # completar GROQ_API_KEY
make start                  # construye y levanta TODO (la primera vez tarda varios minutos)
```

| Qué | Dónde |
|---|---|
| Web (React) | <http://localhost:3000> |
| API + docs interactivas | <http://localhost:8000/docs> |
| Salud del sistema | <http://localhost:8000/api/health> |

`make start` levanta MongoDB, Chroma, carga los datos (servicio `seed`), el backend y el frontend. `make help` lista todos los comandos.

## Probar el flujo (acceso para la cátedra)

En la web, la pantalla de chat trae 4 botones con estas entradas. También se pueden pegar a mano o usar `POST /api/chat` desde `/docs`.

| Caso | Entrada | Resultado esperado |
|---|---|---|
| ✅ **Exitoso** | *Tengo un casamiento a la noche en enero. Busco un saco que combine con mi pantalón negro de vestir. Uso talle L y tengo hasta $300.000 como máximo; si alcanza, también una camisa.* | Un saco oscuro de verano + camisa con id, talle, stock y precio; el pantalón figura como **Tuyo**; total ≤ $300.000; citas a guías. Luego probar **"Mostrame otra alternativa"** (mantiene el contexto). Para el cambio de preferencia: *Tengo un casamiento a la noche en julio. Busco un saco que combine con mi pantalón negro. Talle L, hasta $350.000.* y después **"El negro no me convence. ¿Hay algo en bordó?"** → saco bordó con stock en L. |
| ⚠️ **Restricción incumplida** | *Casamiento de noche en verano, necesito un saco para mi pantalón negro. Talle XL, máximo $100.000.* | No recomienda: identifica el presupuesto como restricción, dice cuánto falta y pregunta qué cambio aceptaría. |
| ⚠️ **Dato faltante** | *Tengo un casamiento de noche y necesito un saco.* | Pide talle y presupuesto en una sola pregunta. |
| ⚠️ **Evidencia insuficiente** | *Voy a una gala de etiqueta en invierno. Busco una falda de color verde. Talle S, presupuesto $150.000.* | Dice que ninguna falda de gala del catálogo es verde y no inventa (depende del criterio blando del LLM: puede variar con el modelo real). |

### Probar con el catálogo y el stock

La pestaña **Catálogo** lista los productos con su stock por talle. Sirve para contrastar al asistente:
1. Marcá prendas (p. ej. `SAC-002` y `CAM-001`), elegí talle y presupuesto y apretá **Verificar conjunto**: te dice si es viable, qué está agotado y cuánto falta, con la misma fuente (MongoDB) que usa el asistente.
2. Hacé clic en un número de stock para cambiarlo y armar escenarios (por ejemplo, dejar `SAC-002` en 0 en talle M) y volvé al **Chat** para ver cómo reacciona el asistente.
3. `make seed` restablece los datos originales. Para bloquear la edición: `PERMITIR_EDITAR_STOCK=0` en `.env`.

Pestañas **Conjunto** (prendas propias vs catálogo, total, explicación, citas) y **Ranking** (orden semántico vs híbrido por candidato).

**Reiniciar la conversación:** botón *Reiniciar conversación* arriba del chat (pide confirmar) o *Nueva conversación* en el encabezado. Borra el historial guardado en MongoDB y vuelve a empezar; no restablece el stock (eso es `make seed`). Cada respuesta muestra cuánto tardó.

## Repetir la validación

```bash
make eval        # 10 casos: chequeos automáticos contra MongoDB + LLM juez (gpt-oss-20b)
```
Genera `backend/eval/resultados/resultados.md` y `.json` (entrada, esperado, observado, chequeos, juez). Un caso se aprueba por los chequeos automáticos; el juez es complementario. Tarda unos 10 minutos. Detalle en [`docs/specs/08-evaluacion.md`](docs/specs/08-evaluacion.md).

Otros: `make conexion` (Groq, Mongo, Chroma, embeddings) · `make umbral` (Recall@k, MRR, calibración) · `make seed` (recargar datos) · `make reset` (borrar volúmenes).

Inventario y negociación: `docker compose exec backend python -m scripts.evaluar_negociador` (sin LLM; con `--agente` mide además el Negociador usando Groq).

## Stack y qué hace cada pieza

| Pieza | Función |
|---|---|
| **LangGraph** | Grafo con bifurcaciones, estado entre turnos y checkpointer en MongoDB |
| **LangChain + ChatGroq** | LLM, `@tool`, `with_structured_output` |
| **Groq** `openai/gpt-oss-120b` | Agentes y pasos LLM · juez: `openai/gpt-oss-20b` (distinto, para no autoevaluarse) |
| **Chroma** (coseno) | RAG sobre fichas y guías · embeddings `paraphrase-multilingual-MiniLM-L12-v2` |
| **MongoDB** | `productos` (precio y stock por talle) y `conversaciones` (estado) |
| **FastAPI** | API de prueba y documentación interactiva |
| **Vite + React + TS** | Interfaz |
| DeepAgents | **No se usa**: el flujo es corto y conocido |

Arquitectura, diagramas y decisiones: [`docs/specs/01-arquitectura.md`](docs/specs/01-arquitectura.md).

## Datos y persistencia

- `data/productos.json`: 80 productos sintéticos (8 categorías × 10, formalidad 1–5, stock por talle XS–XL; catálogo de Martin, convertido con `backend/scripts/importar_productos.py`). Alimenta Chroma (descripción y metadata) y MongoDB (precio y stock), con el mismo id.
- `data/guias/*.md`: 9 guías de estilo (una por clave de evento + una general); cada guía de evento declara su formalidad mínima.
- **Claves fijas:** 9 eventos (`casamiento_dia`, `casamiento_noche`, `cumpleanos`, `evento_corporativo`, `fiesta_casual`, `gala`, `graduacion`, `bautismo`, `otro`) y 8 categorías (`saco`, `camisa`, `pantalon`, `vestido`, `falda`, `blusa`, `zapatos`, `corbata`). Ver `docs/specs/02-contrato-datos.md`.
- Procedencia: datos **sintéticos** escritos para este trabajo; la tienda es ficticia.
- Operaciones NoSQL: verificar stock/precio (`$in`), buscar alternativas (`stock.<talle> > 0`, `precio <= tope`) y guardar/recuperar el estado de la conversación (checkpointer).

## Desarrollo sin contenedores para la app

```bash
make dev-bases     # MongoDB y Chroma en Docker
make dev-seed      # cargar datos
make dev-backend   # FastAPI con recarga (requiere uv)  → :8000
make dev-frontend  # Vite → :5173
```

Python 3.12 (uv) · Node 22. Versiones de dependencias en `backend/pyproject.toml` y `frontend/package.json`.

## Estructura

```
data/              productos.json · guias/
backend/app/       contrato · rag · relevancia · estilista · inventario · negociador · pasos_llm · grafo · api
backend/scripts/   cargar_mongo · indexar_chroma · seed · probar_conexion · calibrar_umbral · importar_productos
backend/eval/      casos.json · rubrica_juez.md · correr_eval.py
frontend/          Vite + React
docs/specs/        especificaciones
.claude/skills/    skills del proyecto · CLAUDE.md
docker-compose.yml · Makefile · .env.example · INFORME.md
```

## Trabajo en equipo

Se trabaja en ramas por funcionalidad (p. ej. `propuesta-catalogo-evento`) integradas a `main` con pull request revisado por otro integrante; las partes son RAG (A), inventario (B) y grafo (C). Cada uno con su propia key de Groq en su `.env` (no se sube). Ver [`CLAUDE.md`](CLAUDE.md) para las reglas del proyecto y las desviaciones respecto del acuerdo del grupo (React + FastAPI en lugar de Streamlit).

## Limitaciones conocidas

- `UMBRAL_SCORE` (0.25) se calibró con 12 consultas etiquetadas a mano (Recall@5 0.91, MRR 0.94); los scores de relevantes y no relevantes se solapan, así que el umbral es solo un piso y el filtrado fino lo hacen las reglas duras y el criterio blando. Repetir `make umbral` si cambia el catálogo.
- Sin perfil de usuario ni filtrado colaborativo (no hay datos de usuarios).
- Sin carga de fotos de prendas propias (el modelo no es multimodal).
- El Verificador de respuesta valida ids y montos escritos con cifras; no detecta montos escritos con palabras ("doscientos mil").
- Las alternativas del Negociador cumplen formalidad y temporada, pero no se filtran por color ni estilo.
- Un evento que no encaja en las 9 claves es `otro`: se recomienda sin formalidad mínima y con una advertencia.
- Una prenda pedida que no es una de las 8 categorías (p. ej. una cartera) no se busca: el asistente avisa que no está en el catálogo y pregunta qué prenda quiere.
- Cuota de Groq: con una cuenta gratuita, `make eval` completo consume buena parte de la cuota diaria de `gpt-oss-120b`. Para probar casos sueltos: `docker compose exec backend python -m eval.correr_eval --solo C1_tipico,C4_restriccion_incumplida`.
