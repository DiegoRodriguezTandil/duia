import { useEffect, useRef, useState } from 'react'
import type { Turno } from '../types'

interface Props {
  turnos: Turno[]
  cargando: boolean
  error: string | null
  sugerencias: string[]
  ejemplos: { etiqueta: string; texto: string }[]
  onEnviar: (texto: string) => void
}

export default function ChatPanel({ turnos, cargando, error, sugerencias, ejemplos, onEnviar }: Props) {
  const [texto, setTexto] = useState('')
  const [espera, setEspera] = useState(0)
  const fin = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!cargando) return
    setEspera(0)
    const t0 = Date.now()
    const id = setInterval(() => setEspera(Math.floor((Date.now() - t0) / 1000)), 1000)
    return () => clearInterval(id)
  }, [cargando])

  useEffect(() => {
    fin.current?.scrollIntoView({ block: 'end' })
  }, [turnos, cargando])

  const enviar = (t: string) => {
    const limpio = t.trim()
    if (!limpio || cargando) return
    onEnviar(limpio)
    setTexto('')
  }

  return (
    <section className="panel chat" aria-label="Conversación">
      <div className="msgs" role="log" aria-live="polite">
        {turnos.length === 0 && (
          <div className="vacio">
            <p>
              Contame para qué evento necesitás un conjunto. Con el <b>evento</b>, tu <b>talle</b> y tu <b>presupuesto</b> máximo
              puedo buscar en el catálogo.
            </p>
            <div className="qr">
              {ejemplos.map((e) => (
                <button key={e.etiqueta} onClick={() => enviar(e.texto)}>
                  {e.etiqueta}
                </button>
              ))}
            </div>
          </div>
        )}
        {turnos.map((t, i) => (
          <div key={i} className={`m ${t.rol === 'usuario' ? 'u' : 'a'}`}>
            {t.texto.split('\n\n').map((p, j) => (
              <p key={j}>{p}</p>
            ))}
            {t.segundos !== undefined && <span className="tiempo">respondió en {segundosTexto(t.segundos)}</span>}
          </div>
        ))}
        {cargando && (
          <div className="sys" role="status">
            Buscando guías, verificando talle, stock y precio… {espera > 0 && `${espera} s`}
          </div>
        )}
        {error && (
          <div className="sys bad" role="alert">
            <b>{error}</b>
          </div>
        )}
        {!cargando && sugerencias.length > 0 && (
          <div className="qr">
            {sugerencias.map((s) => (
              <button key={s} onClick={() => enviar(s)}>
                {s}
              </button>
            ))}
          </div>
        )}
        <div ref={fin} />
      </div>
      <form
        className="composer"
        onSubmit={(e) => {
          e.preventDefault()
          enviar(texto)
        }}
      >
        <input
          type="text"
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
          placeholder="Escribí un mensaje…"
          autoComplete="off"
          aria-label="Mensaje"
          maxLength={1000}
        />
        <button className="btn primary" disabled={cargando || !texto.trim()}>
          Enviar
        </button>
      </form>
    </section>
  )
}

function segundosTexto(s: number) {
  return `${s.toLocaleString('es-AR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} s`
}
