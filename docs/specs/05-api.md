# 05 · API (FastAPI)

Base: `http://localhost:8000` · docs interactivas: `/docs` · el frontend usa `/api` (proxy de Vite en dev, nginx en Docker).

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/chat` | Un turno. Body `{mensaje, session_id?}`. Sin `session_id` crea una conversación |
| GET | `/api/sesiones/{id}` | Recupera mensajes, preferencias y último `ui` desde Mongo |
| DELETE | `/api/sesiones/{id}` | Borra la conversación |
| GET | `/api/catalogo?categoria=&talle=` | Consulta directa a Mongo (para verificar a mano) |
| GET | `/api/productos/{id}` | Ficha con stock por talle |
| GET | `/api/health` | Groq key, Mongo (n.º productos), Chroma (n.º chunks) |

Errores: `503` con `detail` si falla el turno (Groq caído, Mongo caído…); `422` en filtros inválidos; `404` sesión/producto inexistente.

## Respuesta de `POST /api/chat` (`ChatResponse`)
```jsonc
{
  "session_id": "…",
  "respuesta": "texto para el chat",
  "estado": "recomendacion | faltan_datos | restriccion | sin_evidencia | fuera_de_tema",
  "contexto": { "evento","momento","temporada","talle","presupuesto","prendas_propias":[{"categoria","descripcion"}],"prendas_buscadas":[],"detalles" },
  "conjunto": [
    { "origen":"catalogo","id":"SAC-002","nombre":"…","categoria":"saco","talle":"M","stock":3,"precio":198500,"color":"…","color_hex":"#22304F" },
    { "origen":"propia","categoria":"pantalon","descripcion":"pantalón negro" }
  ],
  "total": 253400,                 // suma de prendas del catálogo; null si no hay recomendación
  "explicacion": "…",              // del Recomendador (verificado)
  "citas": [ {"fuente":"casamiento_noche","seccion":"Colores y combinaciones"} ],
  "ranking": { "saco": [ {"id","nombre","semantica","contexto","hibrido","viable","motivo","pos_semantica","pos_hibrido"} ] },
  "diagnostico": { "restriccion":"presupuesto|stock|evidencia|sin_candidatos", "falta":24000, "detalle":"…", "faltan":[…] } ,
  "sugerencias": ["Otra alternativa", "Cambiar el presupuesto"],   // respuestas rápidas para la UI
  "advertencias": ["No encontré una guía de estilo para …"]
}
```
Garantías: `precio`, `stock` y `talle` de los ítems `catalogo` provienen de Mongo en ese turno; `total ≤ contexto.presupuesto` cuando `estado = recomendacion`.
