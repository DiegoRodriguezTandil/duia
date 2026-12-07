import { useState } from 'react'
import { NOMBRE_CATEGORIA } from '../format'
import type { FilaRanking } from '../types'

const Y = (i: number) => 52 + i * 34

function Slope({ filas }: { filas: FilaRanking[] }) {
  const sem = [...filas].sort((a, b) => a.pos_semantica - b.pos_semantica)
  const hib = Object.fromEntries(filas.map((f) => [f.id, f.pos_hibrido - 1]))
  return (
    <div className="slope">
      <svg viewBox={`0 0 760 ${filas.length * 34 + 44}`} role="img" aria-label="Orden semántico frente al orden híbrido">
        <text className="h" x="0" y="20">SEMÁNTICA</text>
        <text className="h" x="760" y="20" textAnchor="end">HÍBRIDO</text>
        {sem.map((f, i) => (
          <line key={f.id} x1="215" y1={Y(i) - 4} x2="545" y2={Y(hib[f.id]) - 4} stroke={f.viable ? 'var(--ok)' : 'var(--warn)'} strokeWidth="1.6" strokeDasharray={f.viable ? undefined : '4 3'} />
        ))}
        {sem.map((f, i) => (
          <g key={f.id}>
            <text x="0" y={Y(i)}><tspan className="m">{i + 1}. </tspan>{f.id}</text>
            <text className="m" x="205" y={Y(i)} textAnchor="end">{f.semantica.toFixed(2)}</text>
          </g>
        ))}
        {[...filas].sort((a, b) => a.pos_hibrido - b.pos_hibrido).map((f, i) => (
          <g key={f.id}>
            <text className="m" x="555" y={Y(i)}>{f.hibrido.toFixed(2)}</text>
            <text x="760" y={Y(i)} textAnchor="end">{f.id}</text>
          </g>
        ))}
      </svg>
    </div>
  )
}

export default function RankingView({ ranking }: { ranking: Record<string, FilaRanking[]> | undefined }) {
  const cats = Object.keys(ranking ?? {})
  const [cat, setCat] = useState<string | null>(null)
  if (!ranking || cats.length === 0) {
    return <div className="panel pad"><p className="muted">El ranking aparece cuando el asistente llega a verificar candidatos en el inventario.</p></div>
  }
  const actual = cat && ranking[cat] ? cat : cats[0]
  const filas = ranking[actual]
  return (
    <>
      <div className="head">
        <h2>Dos maneras de ordenar los mismos candidatos</h2>
        <p>
          <b>Semántica</b>: parecido entre tu pedido y la ficha. <b>Híbrido</b>: 0,6 × compatibilidad de contexto (formalidad del evento, temporada,
          disponibilidad en tu talle, precio y detalles pedidos) + 0,4 × semántica. Verde: viable. Rojo: no viable.
        </p>
      </div>
      <div className="stack">
        {cats.length > 1 && (
          <div className="qr" role="tablist" aria-label="Categoría">
            {cats.map((c) => (
              <button key={c} role="tab" aria-selected={c === actual} className={c === actual ? 'on' : ''} onClick={() => setCat(c)}>
                {NOMBRE_CATEGORIA[c] ?? c}
              </button>
            ))}
          </div>
        )}
        <section className="panel pad"><Slope filas={filas} /></section>
        <section className="panel">
          <div className="tblw">
            <table>
              <thead>
                <tr><th>Producto</th><th className="r">Semántica</th><th className="r">Contexto</th><th className="r">Híbrido</th><th>Posición</th><th>Estado</th></tr>
              </thead>
              <tbody>
                {[...filas].sort((a, b) => a.pos_hibrido - b.pos_hibrido).map((f) => (
                  <tr key={f.id}>
                    <td><span className="mono">{f.id}</span> <span className="muted">{f.nombre}</span></td>
                    <td className="r">{f.semantica.toFixed(2)}</td>
                    <td className="r">{f.contexto.toFixed(2)}</td>
                    <td className="r"><b>{f.hibrido.toFixed(2)}</b></td>
                    <td className="num">{f.pos_semantica}.º → {f.pos_hibrido}.º</td>
                    <td>{f.viable ? <span className="pill ok">viable</span> : <span className="pill warn" title={f.motivo ?? ''}>{f.motivo ?? 'no seleccionado'}</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </>
  )
}
