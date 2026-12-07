import { dinero, mayus, NOMBRE_CATEGORIA, NOMBRE_EVENTO } from '../format'
import type { Contexto, Health } from '../types'
import Swatch from './Swatch'

const vacio = <span className="muted">—</span>

export default function ContextPanel({ ctx, salud }: { ctx: Contexto | null; salud: Health | null }) {
  const filas: [string, React.ReactNode][] = [
    ['Evento', ctx?.evento ? (NOMBRE_EVENTO[ctx.evento] ?? mayus(ctx.evento)) : vacio],
    ['Momento', ctx?.momento ? (ctx.momento === 'noche' ? 'Noche' : 'Día') : vacio],
    ['Temporada', ctx?.temporada ? mayus(ctx.temporada) : vacio],
    ['Talle', ctx?.talle ?? vacio],
    ['Presupuesto', ctx?.presupuesto ? dinero(ctx.presupuesto) : vacio],
    ['Detalles', ctx?.detalles ?? vacio],
    ['Busca', ctx?.prendas_buscadas?.length ? ctx.prendas_buscadas.map((c) => NOMBRE_CATEGORIA[c] ?? c).join(', ') : vacio],
  ]
  return (
    <aside className="panel pad side stack" aria-label="Contexto de la conversación">
      <div className="stack" style={{ gap: 8 }}>
        <span className="sec">En esta conversación</span>
        <ul className="ctx">
          {filas.map(([k, v]) => (
            <li key={k}>
              <span className="k">{k}</span>
              <span>{v}</span>
            </li>
          ))}
        </ul>
      </div>
      <div className="stack" style={{ gap: 8 }}>
        <span className="sec">Tus prendas</span>
        {ctx?.prendas_propias?.length ? (
          ctx.prendas_propias.map((p, i) => (
            <div className="owni" key={i}>
              <div className="thumb">
                <Swatch categoria={p.categoria} color="#2a2830" />
              </div>
              <span>
                {mayus(p.descripcion)}
                <br />
                <span className="note">dicho en el chat</span>
              </span>
            </div>
          ))
        ) : (
          <p className="note">Todavía no mencionaste prendas propias.</p>
        )}
      </div>
      <div className="stack" style={{ gap: 6 }}>
        <span className="sec">Sistema</span>
        {salud ? (
          <ul className="ctx">
            <li><span className="k">Groq</span><span className={salud.groq_api_key ? 'y' : 'n'}>{salud.groq_api_key ? 'clave cargada' : 'sin clave'}</span></li>
            <li><span className="k">MongoDB</span><span className={salud.mongodb.ok ? 'y' : 'n'}>{salud.mongodb.ok ? `${salud.mongodb.productos} productos` : 'sin conexión'}</span></li>
            <li><span className="k">Chroma</span><span className={salud.chroma.ok ? 'y' : 'n'}>{salud.chroma.ok ? `${salud.chroma.productos} fichas · ${salud.chroma.guias} guías` : 'sin conexión'}</span></li>
          </ul>
        ) : (
          <p className="note n">Backend sin respuesta.</p>
        )}
      </div>
    </aside>
  )
}
