// Payload de POST /api/chat (ver docs/specs/05-api.md)
export type EstadoRespuesta = 'recomendacion' | 'faltan_datos' | 'restriccion' | 'sin_evidencia' | 'fuera_de_tema'

export interface ItemCatalogo {
  origen: 'catalogo'
  id: string
  nombre: string
  categoria: string
  talle: string
  stock: number
  precio: number
  color: string
  color_hex: string
}

export interface ItemPropio {
  origen: 'propia'
  categoria: string
  descripcion: string
}

export type Item = ItemCatalogo | ItemPropio

export interface Contexto {
  evento: string | null
  momento: string | null
  temporada: string | null
  talle: string | null
  presupuesto: number | null
  prendas_propias: { categoria: string; descripcion: string }[]
  prendas_buscadas: string[]
  detalles: string | null
}

export interface FilaRanking {
  id: string
  nombre: string
  semantica: number
  contexto: number
  hibrido: number
  viable: boolean
  motivo: string | null
  pos_semantica: number
  pos_hibrido: number
}

export interface Diagnostico {
  restriccion?: string
  categoria?: string
  falta?: number | null
  detalle?: string
  faltan?: string[]
  [k: string]: unknown
}

export interface ChatResponse {
  session_id: string
  respuesta: string
  estado: EstadoRespuesta
  contexto: Contexto
  conjunto: Item[]
  total: number | null
  explicacion: string | null
  respaldo?: string | null // motivo por el que se usó el texto determinista (null: texto del LLM verificado)
  citas: { fuente: string; seccion: string }[]
  ranking: Record<string, FilaRanking[]>
  diagnostico: Diagnostico | null
  sugerencias: string[]
  advertencias: string[]
}

export interface Turno {
  rol: 'usuario' | 'asistente'
  texto: string
  segundos?: number // solo frontend: cuánto tardó la respuesta (no viene de la API)
}

export interface Health {
  ok: boolean
  groq_api_key: boolean
  modelo: string
  mongodb: { ok: boolean; productos?: number }
  chroma: { ok: boolean; productos?: number; guias?: number }
}

// --- Catálogo y probador (GET /api/catalogo, POST /api/conjuntos/verificar, PUT /api/productos/{id}/stock)
export type Talle = 'XS' | 'S' | 'M' | 'L' | 'XL'
export const TALLES: Talle[] = ['XS', 'S', 'M', 'L', 'XL']

export interface CatalogoItem {
  id: string
  nombre: string
  categoria: string
  precio: number
  stock: Record<Talle, number>
  stock_total: number
  color: string | null
  color_hex: string | null
  formalidad: number | null
  temporada: string | null
  material: string | null
}

export interface ItemVerificado {
  id: string
  estado: 'ok' | 'agotado' | 'inexistente'
  nombre?: string
  categoria?: string
  precio?: number
  stock_talle?: number
  talles_con_stock?: Talle[]
}

export interface Verificacion {
  talle: Talle
  items: ItemVerificado[]
  total: number
  presupuesto: number | null
  falta: number
  dentro_presupuesto: boolean
  viable: boolean
  problemas: string[]
  advertencias: string[]
}

export interface FiltrosCatalogo {
  categoria: string
  talle: string
  q: string
  con_stock: boolean
  precio_max: string
}
