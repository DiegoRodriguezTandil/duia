import type { ChatResponse, Health, Turno } from './types'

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
