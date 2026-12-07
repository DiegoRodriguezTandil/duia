import type { CatalogoItem, ChatResponse, FiltrosCatalogo, Health, Talle, Turno, Verificacion } from './types'

async function pedir<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(url, { headers: { 'Content-Type': 'application/json' }, ...init })
  if (!r.ok) {
    let detalle = `Error ${r.status}`
    try {
      detalle = (await r.json()).detail ?? detalle
    } catch {
      /* respuesta sin JSON */
    }
    throw new Error(detalle)
  }
  return r.json() as Promise<T>
}

export const enviar = (mensaje: string, session_id: string | null) =>
  pedir<ChatResponse>('/api/chat', { method: 'POST', body: JSON.stringify({ mensaje, session_id }) })

export const recuperarSesion = (id: string) =>
  pedir<{ mensajes: Turno[]; ui: Omit<ChatResponse, 'session_id' | 'respuesta'> | null; respuesta: string }>(`/api/sesiones/${id}`)

export const borrarSesion = (id: string) => pedir<{ borrados: number }>(`/api/sesiones/${id}`, { method: 'DELETE' })

export const salud = () => pedir<Health>('/api/health')

export function catalogo(f: FiltrosCatalogo) {
  const p = new URLSearchParams()
  if (f.categoria) p.set('categoria', f.categoria)
  if (f.talle) p.set('talle', f.talle)
  if (f.q.trim()) p.set('q', f.q.trim())
  if (f.con_stock) p.set('con_stock', 'true')
  if (f.precio_max) p.set('precio_max', f.precio_max)
  return pedir<CatalogoItem[]>(`/api/catalogo?${p}`)
}

export const editarStock = (id: string, talle: Talle, cantidad: number) =>
  pedir<unknown>(`/api/productos/${id}/stock`, { method: 'PUT', body: JSON.stringify({ talle, cantidad }) })

export const verificarConjunto = (ids: string[], talle: Talle, presupuesto: number | null) =>
  pedir<Verificacion>('/api/conjuntos/verificar', { method: 'POST', body: JSON.stringify({ ids, talle, presupuesto }) })
