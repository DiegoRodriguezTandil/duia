import { useCallback, useEffect, useRef, useState } from 'react'
import { borrarSesion, enviar, recuperarSesion, salud } from './api'
import CatalogoView from './components/CatalogoView'
import ChatPanel from './components/ChatPanel'
import ContextPanel from './components/ContextPanel'
import OutfitView from './components/OutfitView'
import RankingView from './components/RankingView'
import type { ChatResponse, Health, Turno } from './types'

type Pestana = 'chat' | 'conjunto' | 'ranking' | 'catalogo'
const PESTANAS: [Pestana, string][] = [['chat', 'Chat'], ['conjunto', 'Conjunto'], ['ranking', 'Ranking'], ['catalogo', 'Catálogo']]
const CLAVE = 'hilvan.session'

// Entradas preparadas para la cátedra: un caso exitoso y casos problemáticos
const EJEMPLOS = [
  { etiqueta: 'Caso exitoso', texto: 'Tengo un casamiento a la noche en enero. Busco un saco que combine con mi pantalón negro de vestir. Uso talle L y tengo hasta $300.000 como máximo; si alcanza, también una camisa.' },
  { etiqueta: 'Restricción incumplida', texto: 'Casamiento de noche en verano, necesito un saco para mi pantalón negro. Talle XL, máximo $100.000.' },
  { etiqueta: 'Faltan datos', texto: 'Tengo un casamiento de noche y necesito un saco.' },
  { etiqueta: 'Evidencia insuficiente', texto: 'Voy a una gala de etiqueta en invierno. Busco una falda de color verde. Talle S, presupuesto $150.000.' },
]

export default function App() {
  const [pestana, setPestana] = useState<Pestana>('chat')
  const [sesion, setSesion] = useState<string | null>(() => localStorage.getItem(CLAVE))
  const [turnos, setTurnos] = useState<Turno[]>([])
  const [ultima, setUltima] = useState<ChatResponse | null>(null)
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [estadoSistema, setEstadoSistema] = useState<Health | null>(null)

  const generacion = useRef(0) // se incrementa al reiniciar: las respuestas de pedidos anteriores se descartan

  const refrescarSalud = useCallback(() => salud().then(setEstadoSistema).catch(() => setEstadoSistema(null)), [])

  useEffect(() => {
    refrescarSalud()
    if (!sesion) return
    recuperarSesion(sesion)
      .then((s) => {
        setTurnos(s.mensajes)
        if (s.ui) setUltima({ ...s.ui, session_id: sesion, respuesta: s.respuesta })
      })
      .catch(() => localStorage.removeItem(CLAVE)) // sesión borrada o inexistente
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const alEnviar = async (texto: string) => {
    const g = generacion.current
    setError(null)
    setCargando(true)
    setTurnos((t) => [...t, { rol: 'usuario', texto }])
    const inicio = performance.now()
    try {
      const r = await enviar(texto, sesion)
      const segundos = (performance.now() - inicio) / 1000
      if (g !== generacion.current) return // la conversación se reinició mientras esperaba
      setSesion(r.session_id)
      localStorage.setItem(CLAVE, r.session_id)
      setTurnos((t) => [...t, { rol: 'asistente', texto: r.respuesta, segundos }])
      setUltima(r)
    } catch (e) {
      if (g !== generacion.current) return
      setError(e instanceof Error ? e.message : 'Error desconocido')
    } finally {
      if (g === generacion.current) setCargando(false)
    }
  }

  const nueva = async () => {
    generacion.current += 1
    const anterior = sesion
    localStorage.removeItem(CLAVE)
    setSesion(null)
    setCargando(false)
    setTurnos([])
    setUltima(null)
    setError(null)
    setPestana('chat')
    if (anterior) await borrarSesion(anterior).catch(() => undefined) // si falla, igual queda una conversación nueva
  }

  return (
    <div className="wrap">
      <header className="top">
        <div className="logo" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
            <path d="M10 6.2a2 2 0 1 1 2.6 1.9c-.4.1-.6.5-.6.9v1" />
            <path d="M12 10 3.2 16.1a1.3 1.3 0 0 0 .7 2.4h16.2a1.3 1.3 0 0 0 .7-2.4L12 10Z" />
          </svg>
        </div>
        <div className="brand">
          <b>Hilván</b>
          <span>Asistente de vestuario · tienda ficticia</span>
        </div>
        <span className="sp" />
        <nav className="tabs" aria-label="Secciones">
          {PESTANAS.map(([k, l]) => (
            <button key={k} aria-pressed={pestana === k} onClick={() => setPestana(k)}>
              {l}
            </button>
          ))}
        </nav>
        <button className="btn" onClick={nueva}>Nueva conversación</button>
        <a className="tag" href="/docs" target="_blank" rel="noreferrer">API /docs</a>
      </header>

      <main>
        {pestana === 'chat' && (
          <>
            <div className="head">
              <h2>Buscá tu conjunto</h2>
              <p>El asistente recuerda lo que le dijiste y lo mantiene aunque pidas otra alternativa o cambies de idea. Precio, talle y stock salen siempre de la base de datos.</p>
            </div>
            <div className="cols c2">
              <ChatPanel turnos={turnos} cargando={cargando} error={error} sugerencias={ultima?.sugerencias ?? []} ejemplos={EJEMPLOS} onEnviar={alEnviar} onReiniciar={nueva} />
              <ContextPanel ctx={ultima?.contexto ?? null} salud={estadoSistema} />
            </div>
          </>
        )}
        {pestana === 'conjunto' && <OutfitView r={ultima} />}
        {pestana === 'ranking' && <RankingView ranking={ultima?.ranking} />}
        {pestana === 'catalogo' && <CatalogoView />}
      </main>
    </div>
  )
}
