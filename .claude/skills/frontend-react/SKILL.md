---
name: frontend-react
description: Trabajar en el frontend de Hilván (Vite + React + TypeScript): pantallas Chat/Conjunto/Ranking, consumo de la API, estilos y accesibilidad.
---
# Frontend React

Leer `docs/specs/07-frontend.md` y `docs/specs/05-api.md`. Prototipo de referencia: `PROTOTYPE-vestuario-fiesta-ui.standalone.html` (descartable).

## Reglas
- El frontend **no calcula** precios, stock ni totales: muestra lo que devuelve `POST /api/chat`.
- `src/types.ts` es espejo de `ChatResponse`; si cambia el payload, cambian ambos y el spec 05.
- Vocabulario único: **Tuyo** / **Catálogo**; **Semántica**, **Contexto**, **Híbrido**.
- Sin librerías de UI/estado: React + `styles.css` (variables claro/oscuro del prototipo).
- Accesibilidad: `role="log"` y `aria-live` en el chat, foco visible, `aria-pressed` en pestañas, nada que dependa solo del color (viable/no viable llevan texto).
- Todas las llamadas por `src/api.ts` con rutas relativas `/api/...` (proxy de Vite en dev; nginx en Docker).

## Procedimiento: agregar un campo o vista
1. Backend: agregar el campo en el `ui` (nodo que corresponda) y documentarlo en `05-api.md`.
2. `types.ts` → componente (`components/`) → pestaña en `App.tsx`.
3. Verificar: `cd frontend && npm run build` (corre `tsc --noEmit` + Vite). Probar con `make dev-*` y con los 4 ejemplos de la pantalla de chat (exitoso, restricción, faltan datos, evidencia insuficiente).

## Agregar una categoría de prenda
Silueta en `components/Swatch.tsx` (`PATHS` y `DETALLE`) y nombre en `format.ts`.

## Comandos
`make dev-frontend` (Vite :5173) · `npm run build` · en Docker `make start` (nginx :3000).
