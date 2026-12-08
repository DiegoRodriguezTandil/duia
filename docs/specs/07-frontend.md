# 07 · Frontend (Vite + React + TypeScript)

Origen: prototipo descartable `PROTOTYPE-vestuario-fiesta-ui.standalone.html` (pantallas Chat, Recomendación, Ranking). Acá se conectó a la API real.

## Pantallas
| Pestaña | Componente | Contenido |
|---|---|---|
| Chat | `ChatPanel` + `ContextPanel` | conversación (cada respuesta muestra cuánto tardó y, mientras espera, los segundos transcurridos), botón *Reiniciar conversación*, respuestas rápidas (`sugerencias`), 4 ejemplos para la cátedra; panel con evento/momento/temporada/talle/presupuesto/detalles, prendas propias y estado del sistema (`/api/health`) |
| Conjunto | `OutfitView` | **Tuyo** (borde punteado) vs **Catálogo** (borde lleno) con id, talle, stock y precio; total vs presupuesto; explicación y citas. Si `restriccion`/`sin_evidencia`: bloque con la condición que falla |
| Ranking | `RankingView` | slopegraph semántica → híbrido por categoría + tabla con puntajes, posiciones y motivo de no viabilidad |
| Catálogo | `CatalogoView` | tabla de productos con **stock por talle** (rojo = agotado) y filtros (categoría, talle, precio máx., texto, solo con stock). **Probador:** marcar prendas, elegir talle y presupuesto y verificar el conjunto contra Mongo (misma fuente que el asistente). Clic en un número de stock lo edita para probar escenarios; si ya había una verificación, se recalcula |

## Vocabulario único (UI)
**Tuyo** / **Catálogo** · puntajes **Semántica**, **Contexto**, **Híbrido** · estados: viable / no viable.

## Reglas
- Todo dato de producto proviene de `ChatResponse`; el frontend **no calcula** precios ni stock.
- `session_id` en `localStorage` (`hilvan.session`); al montar se recupera con `GET /api/sesiones/{id}`.
- **Reiniciar la conversación** (dos entradas, misma función `nueva` de `App.tsx`): botón "Nueva conversación" del encabezado y botón "Reiniciar conversación" del panel de chat (visible si hay mensajes; pide una segunda confirmación que vence a los 4 s). Efecto: borra `hilvan.session`, vacía mensajes, contexto, conjunto y ranking, vuelve a la pestaña Chat y llama a `DELETE /api/sesiones/{id}` (si falla, igual queda una conversación nueva; el siguiente mensaje crea otro `session_id`). Si hay un pedido en vuelo, su respuesta se descarta (contador `generacion`) para que no reaparezca en la conversación nueva. No borra el stock editado en el Catálogo.
- Tipos en `src/types.ts` = espejo de `docs/specs/05-api.md`. Si cambia el payload, cambian los dos.
- Accesibilidad: `role="log"` + `aria-live` en el chat, foco visible, contraste en claro/oscuro (`prefers-color-scheme`), `prefers-reduced-motion`.
- Sin librerías de UI ni de estado: React + CSS propio (`styles.css`, variables del prototipo).

## Desarrollo
```bash
make dev-bases && make dev-seed && make dev-backend   # terminal 1
make dev-frontend                                      # terminal 2 → http://localhost:5173 (proxy /api → :8000)
```
Docker: `frontend/Dockerfile` (build con node, sirve nginx; `/api` y `/docs` van al backend).

## Pendiente
- Foto de prenda propia (del prototipo): requiere modelo multimodal.
- Streaming de la respuesta; hoy un turno tarda varios segundos y se muestra un estado de carga.
