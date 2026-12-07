import { dinero, NOMBRE_CATEGORIA } from '../format'
import type { ChatResponse, Item } from '../types'
import Swatch from './Swatch'

function Pieza({ it }: { it: Item }) {
  if (it.origen === 'propia') {
    return (
      <div className="li own">
        <div className="im"><Swatch categoria={it.categoria} color="#2a2830" /></div>
        <span className="own-tag">Tuyo</span>
        <b>{it.descripcion}</b>
        <span className="meta">dicho en el chat</span>
      </div>
    )
  }
  return (
    <div className="li cat">
      <div className="im"><Swatch categoria={it.categoria} color={it.color_hex} /></div>
      <span className="cat-tag">Catálogo</span>
      <b>{it.nombre}</b>
      <span className="meta num">
        {it.id} · talle {it.talle} · {it.stock} u. · {dinero(it.precio)}
      </span>
    </div>
  )
}

export default function OutfitView({ r }: { r: ChatResponse | null }) {
  if (!r) {
    return (
      <div className="panel pad">
        <p className="muted">Todavía no hay una recomendación. Empezá la conversación en la pestaña Chat.</p>
      </div>
    )
  }
  const presup = r.contexto.presupuesto ?? 0

  if (r.estado === 'recomendacion') {
    return (
      <>
        <div className="head">
          <h2>Tu conjunto</h2>
          <p>Borde punteado: prendas tuyas. Borde lleno: productos del catálogo, con talle, stock y precio verificados en la base.</p>
        </div>
        <div className="cols c2e">
          <section className="panel look">{r.conjunto.map((it, i) => <Pieza key={i} it={it} />)}</section>
          <aside className="stack">
            <section className="panel pad stack" style={{ gap: 8 }}>
              <div className="totalrow">
                <span className="total">{dinero(r.total ?? 0)}</span>
                <span className="note num">de {dinero(presup)}</span>
              </div>
              <div className="bm" role="img" aria-label={`Usás ${Math.round(((r.total ?? 0) / presup) * 100)} % del presupuesto`}>
                <i style={{ width: `${Math.min(100, ((r.total ?? 0) / presup) * 100)}%` }} />
              </div>
            </section>
            <section className="panel pad stack" style={{ gap: 10 }}>
              <span className="sec">Por qué este conjunto</span>
              <p className="why">{r.explicacion}</p>
              {r.citas.length > 0 && (
                <div className="citas">
                  {r.citas.map((c) => <span key={c.fuente + c.seccion} className="cite" title="Guía de estilo recuperada">{c.fuente} · {c.seccion}</span>)}
                </div>
              )}
              {r.advertencias.map((a) => <p key={a} className="note warnnote">{a}</p>)}
            </section>
          </aside>
        </div>
      </>
    )
  }

  if (r.estado === 'restriccion' || r.estado === 'sin_evidencia') {
    const d = r.diagnostico
    return (
      <>
        <div className="head">
          <h2>{r.estado === 'restriccion' ? 'No hay un conjunto que cumpla todo' : 'No hay evidencia suficiente'}</h2>
          <p>El asistente no inventa una recomendación: dice qué condición falla y pregunta qué cambio aceptarías.</p>
        </div>
        <div className="stack">
          <div className="block">
            <b>{d?.restriccion === 'presupuesto' ? 'Lo que bloquea es el presupuesto' : d?.restriccion === 'stock' ? 'Lo que bloquea es el stock en tu talle' : 'Ninguna prenda del catálogo cumple las reglas'}</b>
            <p>{r.respuesta}</p>
            {typeof d?.falta === 'number' && d.falta > 0 && <p className="note num">Faltan {dinero(d.falta)}.</p>}
            {Array.isArray(d?.categorias) ? <p className="note">Categorías sin resultados: {(d.categorias as string[]).map((c) => NOMBRE_CATEGORIA[c] ?? c).join(', ')}.</p> : null}
          </div>
        </div>
      </>
    )
  }

  return (
    <div className="panel pad">
      <p className="muted">{r.respuesta}</p>
    </div>
  )
}
