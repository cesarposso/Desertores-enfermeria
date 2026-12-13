import { useEffect, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { LayoutGroup, motion } from 'motion/react'
import {
  obtenerEstadoAsistente,
  obtenerEstudiantesRiesgo,
} from '../api/cliente'
import type { EstadoAsistente, EstudianteRiesgo } from '../api/cliente'
import { parsearParametrosAsistente, type ModoAsistente } from '../utils/asistenteHelpers'
import AvisoEtico from '../components/AvisoEtico'
import CargandoSpinner from '../components/CargandoSpinner'
import ErrorCartel from '../components/ErrorCartel'
import PanelCopiloto from '../components/asistente/PanelCopiloto'
import PanelSimuladorEntrevista from '../components/asistente/PanelSimuladorEntrevista'
import { KeyRound, MessageSquareHeart, Sparkles } from 'lucide-react'

export default function Asistente() {
  const [searchParams] = useSearchParams()
  const iniciales = parsearParametrosAsistente(`?${searchParams.toString()}`)

  const [tabActiva, setTabActiva] = useState<ModoAsistente>(iniciales.modo)
  const [codigoEstudiante, setCodigoEstudiante] = useState<string>(iniciales.codigoEstudiante)
  const [estadoIA, setEstadoIA] = useState<EstadoAsistente | null>(null)
  const [estudiantes, setEstudiantes] = useState<EstudianteRiesgo[]>([])
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [recargarSeq, setRecargarSeq] = useState(0)

  const tabCopilotoRef = useRef<HTMLButtonElement>(null)
  const tabEntrevistaRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    let activo = true
    async function inicializar() {
      try {
        const [resEstado, resEstudiantes] = await Promise.all([
          obtenerEstadoAsistente(),
          obtenerEstudiantesRiesgo(),
        ])
        if (!activo) return
        setEstadoIA(resEstado)
        setEstudiantes([...resEstudiantes].sort((a, b) => b.probabilidad_riesgo - a.probabilidad_riesgo))
        setError(null)
      } catch (err: unknown) {
        if (!activo) return
        const msg = err instanceof Error ? err.message : 'No fue posible conectar con el Asistente IA'
        setError(msg)
      } finally {
        if (activo) setCargando(false)
      }
    }
    void inicializar()
    return () => {
      activo = false
    }
  }, [recargarSeq])

  const handleTabKeyDown = (e: React.KeyboardEvent, actual: ModoAsistente) => {
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      e.preventDefault()
      if (actual === 'copiloto') {
        setTabActiva('entrevista')
        tabEntrevistaRef.current?.focus()
      } else {
        setTabActiva('copiloto')
        tabCopilotoRef.current?.focus()
      }
    } else if (e.key === 'Home') {
      e.preventDefault()
      setTabActiva('copiloto')
      tabCopilotoRef.current?.focus()
    } else if (e.key === 'End') {
      e.preventDefault()
      setTabActiva('entrevista')
      tabEntrevistaRef.current?.focus()
    }
  }

  if (cargando) {
    return <CargandoSpinner mensaje="Preparando Asistente IA y base de conocimiento RAG..." />
  }

  if (error) {
    return (
      <div className="max-w-2xl">
        <ErrorCartel
          mensaje={error}
          onReintentar={() => {
            setError(null)
            setCargando(true)
            setRecargarSeq((n) => n + 1)
          }}
        />
      </div>
    )
  }

  const configurado = Boolean(estadoIA?.configurado)

  return (
    <div className="space-y-6">
      {/* Encabezado + píldora segmentada */}
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight text-zinc-900 dark:text-[#F4F4F5]">
            Asistente IA de Tutoría Preventiva
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-zinc-600 dark:text-[#A1A1AA]">
            Copiloto multiagente conectado a predicciones reales + RAG pedagógico y simulador de
            entrevista tutorial · Universidad de Pamplona.
          </p>
        </div>

        <LayoutGroup id="asistente-tabs">
          <div
            role="tablist"
            aria-label="Modos del Asistente IA"
            className="inline-flex self-start rounded-full border border-black/5 bg-white px-2 py-1.5 shadow-xs dark:border-white/10 dark:bg-[#18181B]"
          >
            <button
              ref={tabCopilotoRef}
              id="tab-copiloto"
              type="button"
              role="tab"
              aria-selected={tabActiva === 'copiloto'}
              aria-controls="panel-copiloto"
              tabIndex={tabActiva === 'copiloto' ? 0 : -1}
              onClick={() => setTabActiva('copiloto')}
              onKeyDown={(e) => handleTabKeyDown(e, 'copiloto')}
              className={`pressable relative inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-medium whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-unipamplona-dorado ${
                tabActiva === 'copiloto'
                  ? 'text-white dark:text-[#18181B]'
                  : 'text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100'
              }`}
            >
              {tabActiva === 'copiloto' && (
                <motion.span
                  layoutId="asistente-tab-activa"
                  transition={{ type: 'spring', duration: 0.3, bounce: 0.12 }}
                  className="absolute inset-0 rounded-full bg-[#18181B] dark:bg-white"
                  aria-hidden="true"
                />
              )}
              <Sparkles className="relative z-10 h-3.5 w-3.5" aria-hidden="true" />
              <span className="relative z-10">Copiloto de Tutoría</span>
            </button>

            <button
              ref={tabEntrevistaRef}
              id="tab-entrevista"
              type="button"
              role="tab"
              aria-selected={tabActiva === 'entrevista'}
              aria-controls="panel-entrevista"
              tabIndex={tabActiva === 'entrevista' ? 0 : -1}
              onClick={() => setTabActiva('entrevista')}
              onKeyDown={(e) => handleTabKeyDown(e, 'entrevista')}
              className={`pressable relative inline-flex items-center gap-2 rounded-full px-4 py-2 text-xs font-medium whitespace-nowrap focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-unipamplona-dorado ${
                tabActiva === 'entrevista'
                  ? 'text-white dark:text-[#18181B]'
                  : 'text-zinc-600 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100'
              }`}
            >
              {tabActiva === 'entrevista' && (
                <motion.span
                  layoutId="asistente-tab-activa"
                  transition={{ type: 'spring', duration: 0.3, bounce: 0.12 }}
                  className="absolute inset-0 rounded-full bg-[#18181B] dark:bg-white"
                  aria-hidden="true"
                />
              )}
              <MessageSquareHeart className="relative z-10 h-3.5 w-3.5" aria-hidden="true" />
              <span className="relative z-10">Simulador de Entrevista</span>
            </button>
          </div>
        </LayoutGroup>
      </div>

      {/* Aviso amigable si falta GEMINI_API_KEY */}
      {estadoIA && !estadoIA.configurado && (
        <div
          role="status"
          className="rounded-[24px] border border-amber-300/80 bg-amber-50/90 p-5 text-xs text-amber-950 dark:border-amber-400/25 dark:bg-amber-500/15 dark:text-amber-100"
        >
          <div className="flex items-start gap-3">
            <KeyRound
              className="mt-0.5 h-5 w-5 shrink-0 text-amber-800 dark:text-amber-300"
              aria-hidden="true"
            />
            <div className="space-y-1">
              <p className="text-sm font-semibold">Configuración pendiente de Gemini API</p>
              <p className="leading-relaxed">
                {estadoIA.mensaje} Copia <code className="font-mono">.env.example</code> a{' '}
                <code className="font-mono">.env</code>, agrega tu{' '}
                <code className="font-mono">GEMINI_API_KEY</code> y reinicia el backend. Base RAG
                disponible: <strong>{estadoIA.documentos_rag}</strong> guías (
                <strong>{estadoIA.chunks_rag}</strong> secciones).
              </p>
            </div>
          </div>
        </div>
      )}

      <div
        id="panel-copiloto"
        role="tabpanel"
        aria-labelledby="tab-copiloto"
        hidden={tabActiva !== 'copiloto'}
        className={tabActiva !== 'copiloto' ? 'hidden' : ''}
      >
        <PanelCopiloto
          estudiantes={estudiantes}
          codigoSeleccionado={codigoEstudiante}
          onCambiarCodigo={setCodigoEstudiante}
          configurado={configurado}
        />
      </div>

      <div
        id="panel-entrevista"
        role="tabpanel"
        aria-labelledby="tab-entrevista"
        hidden={tabActiva !== 'entrevista'}
        className={tabActiva !== 'entrevista' ? 'hidden' : ''}
      >
        <PanelSimuladorEntrevista
          estudiantes={estudiantes}
          codigoSeleccionado={codigoEstudiante}
          onCambiarCodigo={setCodigoEstudiante}
          configurado={configurado}
        />
      </div>

      <AvisoEtico />
    </div>
  )
}
