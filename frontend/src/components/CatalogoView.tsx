import { useCallback, useEffect, useState } from 'react'
import { catalogo, editarStock, verificarConjunto } from '../api'
import { dinero, NOMBRE_CATEGORIA } from '../format'
import { TALLES } from '../types'
import type { CatalogoItem, FiltrosCatalogo, Talle, Verificacion } from '../types'
import Swatch from './Swatch'

const CATEGORIAS = Object.keys(NOMBRE_CATEGORIA)
const FILTROS_INICIALES: FiltrosCatalogo = { categoria: '', talle: '', q: '', con_stock: false, precio_max: '' }

/** Celda de stock: click para editar (escenarios de prueba). Enter guarda, Esc cancela. */
function CeldaStock({ valor, resaltada, onGuardar }: { valor: number; resaltada: boolean; onGuardar: (n: number) => void }) {
  const [editando, setEditando] = useState(false)
  const [txt, setTxt] = useState(String(valor))
  const cerrar = (guardar: boolean) => {
    setEditando(false)
    const n = Number(txt)
    if (guardar && Number.isInteger(n) && n >= 0 && n <= 999 && n !== valor) onGuardar(n)
  }
  return (
    <td className={`r stk ${resaltada ? 'sel' : ''}`}>
      {editando ? (
        <input
          className="stk-in" type="number" min={0} max={999} value={txt} autoFocus aria-label="Nuevo stock"
          onChange={(e) => setTxt(e.target.value)} onBlur={() => cerrar(true)}
          onKeyDown={(e) => { if (e.key === 'Enter') cerrar(true); if (e.key === 'Escape') cerrar(false) }}
        />
      ) : (
        <button className={`stk-b ${valor === 0 ? 'cero' : ''}`} title="Editar stock" onClick={() => { setTxt(String(valor)); setEditando(true) }}>
          {valor === 0 ? '0' : valor}
        </button>
      )}
    </td>
  )
}

export default function CatalogoView() {
  const [f, setF] = useState<FiltrosCatalogo>(FILTROS_INICIALES)
  const [items, setItems] = useState<CatalogoItem[]>([])
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [sel, setSel] = useState<string[]>([])
  const [talle, setTalle] = useState<Talle>('M')
  const [presupuesto, setPresupuesto] = useState('')
  const [resultado, setResultado] = useState<Verificacion | null>(null)

  const cargar = useCallback(() => {
    setCargando(true)
    catalogo(f)
      .then((r) => { setItems(r); setError(null) })
      .catch((e) => setError(e instanceof Error ? e.message : 'No pude cargar el catálogo'))
      .finally(() => setCargando(false))
  }, [f])

  useEffect(() => {
    const t = setTimeout(cargar, 200) // espera a que termine de tipear
    return () => clearTimeout(t)
  }, [cargar])

  const verificar = useCallback(
    (ids: string[]) => {
      if (ids.length === 0) { setResultado(null); return }
      verificarConjunto(ids, talle, presupuesto ? Number(presupuesto) : null)
        .then(setResultado)
        .catch((e) => setError(e instanceof Error ? e.message : 'No pude verificar'))
    },
    [talle, presupuesto],
  )

  const alternar = (id: string) => setSel((s) => (s.includes(id) ? s.filter((x) => x !== id) : [...s, id]))

  const guardarStock = (id: string, t: Talle, n: number) =>
    editarStock(id, t, n)
      .then(() => { cargar(); if (resultado) verificar(sel) }) // si ya había una verificación, se actualiza
      .catch((e) => setError(e instanceof Error ? e.message : 'No pude editar el stock'))

  const set = <K extends keyof FiltrosCatalogo>(k: K, v: FiltrosCatalogo[K]) => setF((x) => ({ ...x, [k]: v }))
  const porId = Object.fromEntries(items.map((i) => [i.id, i]))

  return (
    <>
      <div className="head">
        <h2>Catálogo y stock</h2>
        <p>
          Lo que hay en la base (MongoDB): precio y stock por talle. Armá un conjunto en el <b>probador</b> y verificalo con la misma
          fuente que usa el asistente, para contrastar lo que recomienda el chat. Hacé clic en un número de stock para cambiarlo y
          probar escenarios (por ejemplo, dejar un saco agotado). <span className="muted">«make seed» restablece los datos originales.</span>
        </p>
      </div>

      <div className="cols c2">
        <div className="stack">
          <section className="panel pad filtros" aria-label="Filtros">
            <label>Categoría
              <select value={f.categoria} onChange={(e) => set('categoria', e.target.value)}>
                <option value="">Todas</option>
                {CATEGORIAS.map((c) => <option key={c} value={c}>{NOMBRE_CATEGORIA[c]}</option>)}
              </select>
            </label>
            <label>Con stock en talle
              <select value={f.talle} onChange={(e) => set('talle', e.target.value)}>
                <option value="">Cualquiera</option>
                {TALLES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </label>
            <label>Precio máx. ($)
              <input type="number" min={0} step={1000} value={f.precio_max} onChange={(e) => set('precio_max', e.target.value)} placeholder="sin tope" />
            </label>
            <label className="grow">Buscar
              <input type="search" value={f.q} onChange={(e) => set('q', e.target.value)} placeholder="id o nombre (SAC-002, lino…)" />
            </label>
            <label className="chk">
              <input type="checkbox" checked={f.con_stock} onChange={(e) => set('con_stock', e.target.checked)} /> Solo con stock
            </label>
            <button className="btn" onClick={() => setF(FILTROS_INICIALES)}>Limpiar</button>
          </section>

          {error && <div className="block" role="alert"><b>{error}</b></div>}

          <section className="panel" aria-busy={cargando}>
            <div className="tblw">
              <table className="cat">
                <thead>
                  <tr>
                    <th aria-label="Agregar al probador" />
                    <th>Producto</th>
                    <th className="r">Precio</th>
                    {TALLES.map((t) => <th key={t} className={`r ${t === talle ? 'sel' : ''}`}>{t}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {items.map((i) => (
                    <tr key={i.id} className={sel.includes(i.id) ? 'fila-sel' : ''}>
                      <td>
                        <input type="checkbox" checked={sel.includes(i.id)} onChange={() => alternar(i.id)} aria-label={`Agregar ${i.nombre} al probador`} />
                      </td>
                      <td>
                        <div className="prod">
                          <div className="thumb"><Swatch categoria={i.categoria} color={i.color_hex ?? '#999'} /></div>
                          <div>
                            <div><span className="mono">{i.id}</span> {i.nombre}</div>
                            <div className="note">
                              {NOMBRE_CATEGORIA[i.categoria] ?? i.categoria}
                              {i.formalidad != null && ` · formalidad ${i.formalidad}/5`}
                              {i.temporada && ` · ${i.temporada}`}
                            </div>
                          </div>
                        </div>
                      </td>
                      <td className="r num">{dinero(i.precio)}</td>
                      {TALLES.map((t) => (
                        <CeldaStock key={t} valor={i.stock[t]} resaltada={t === talle} onGuardar={(n) => guardarStock(i.id, t, n)} />
                      ))}
                    </tr>
                  ))}
                  {!cargando && items.length === 0 && (
                    <tr><td colSpan={8} className="muted">Ningún producto cumple los filtros.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
          <p className="note">{items.length} producto(s). Verde/gris: hay stock · rojo: agotado en ese talle. La columna resaltada es el talle del probador.</p>
        </div>

        <aside className="panel pad side stack" aria-label="Probador de conjuntos">
          <span className="sec">Probador de conjuntos</span>
          <div className="filtros-col">
            <label>Talle
              <select value={talle} onChange={(e) => { setTalle(e.target.value as Talle); setResultado(null) }}>
                {TALLES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </label>
            <label>Presupuesto ($)
              <input type="number" min={0} step={1000} value={presupuesto} onChange={(e) => { setPresupuesto(e.target.value); setResultado(null) }} placeholder="opcional" />
            </label>
          </div>

          {sel.length === 0 ? (
            <p className="note">Marcá prendas de la tabla para armar un conjunto.</p>
          ) : (
            <ul className="ctx sel-list">
              {sel.map((id) => (
                <li key={id}>
                  <span><span className="mono">{id}</span> <span className="muted">{porId[id]?.nombre ?? ''}</span></span>
                  <button className="x" aria-label={`Quitar ${id}`} onClick={() => { setSel((s) => s.filter((x) => x !== id)); setResultado(null) }}>×</button>
                </li>
              ))}
            </ul>
          )}
          <div style={{ display: 'flex', gap: 8 }}>
            <button className="btn primary" disabled={sel.length === 0} onClick={() => verificar(sel)}>Verificar conjunto</button>
            <button className="btn" disabled={sel.length === 0} onClick={() => { setSel([]); setResultado(null) }}>Vaciar</button>
          </div>

          {resultado && (
            <div className="stack" style={{ gap: 10 }} role="status">
              <div className={`veredicto ${resultado.viable ? 'ok' : 'no'}`}>
                {resultado.viable ? 'Conjunto viable' : 'Conjunto no viable'} · talle {resultado.talle}
              </div>
              <ul className="ctx">
                {resultado.items.map((i) => (
                  <li key={i.id}>
                    <span><span className="mono">{i.id}</span> <span className="muted">{i.precio != null ? dinero(i.precio) : ''}</span></span>
                    <span className={`pill ${i.estado === 'ok' ? 'ok' : 'warn'}`}>
                      {i.estado === 'ok' ? `ok · ${i.stock_talle} u.` : i.estado}
                    </span>
                  </li>
                ))}
              </ul>
              <div className="totalrow">
                <span className="total" style={{ fontSize: 24 }}>{dinero(resultado.total)}</span>
                {resultado.presupuesto != null && <span className="note num">de {dinero(resultado.presupuesto)}</span>}
              </div>
              {resultado.problemas.length > 0 && (
                <ul className="bul">{resultado.problemas.map((p) => <li key={p} className="n">{p}</li>)}</ul>
              )}
              {resultado.advertencias.map((a) => <p key={a} className="note warnnote">{a}</p>)}
            </div>
          )}
        </aside>
      </div>
    </>
  )
}
