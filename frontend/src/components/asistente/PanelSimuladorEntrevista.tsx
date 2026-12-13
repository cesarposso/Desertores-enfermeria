import { useState } from 'react'
import {
  enviarTurnoEntrevista,
  evaluarEntrevista,
  nivelRiesgoClase,
  nivelRiesgoEtiqueta,
} from '../../api/cliente'
import type {
  EstudianteRiesgo,
  EvaluacionEntrevistaResponse,
  TurnoEntrevista,
} from '../../api/cliente'
import { puedeEvaluarEntrevista } from '../../utils/asistenteHelpers'
import ErrorCartel from '../ErrorCartel'
import FuentesRagChips from './FuentesRagChips'
import {
  Send,
  RotateCcw,
  ClipboardCheck,
  MessageCircle,
  AlertTriangle,
  ThumbsUp,
  Lightbulb,
  HelpCircle,
} from 'lucide-react'

interface Props {
  estudiantes: EstudianteRiesgo[]
  codigoSeleccionado: string
  onCambiarCodigo: (codigo: string) => void
  configurado: boolean
}

interface TurnoUIConMeta extends TurnoEntrevista {
  estadoEmocional?: string
  sugerenciaSutil?: string | null
}

const INPUT_CLASE =
  'w-full rounded-2xl border border-black/10 bg-zinc-50/70 px-3.5 py-2.5 text-sm text-zinc-800 transition-colors focus:border-unipamplona-rojo focus:bg-white focus:outline-none focus:ring-2 focus:ring-unipamplona-dorado dark:border-white/10 dark:bg-[#27272A] dark:text-zinc-100 dark:focus:bg-[#27272A]'

export default function PanelSimuladorEntrevista({
  estudiantes,
  codigoSeleccionado,
  onCambiarCodigo,
  configurado,
}: Props) {
  const codigoEfectivo = codigoSeleccionado || estudiantes[0]?.codigo_estudiante || ''
  const estudianteActual = estudiantes.find(
    (e) => e.codigo_estudiante === codigoEfectivo,
  )

  const [mensajeDocente, setMensajeDocente] = useState('')
  const [turnos, setTurnos] = useState<TurnoUIConMeta[]>([])
  const [evaluacion, setEvaluacion] = useState<EvaluacionEntrevistaResponse | null>(null)
  const [enviandoTurno, setEnviandoTurno] = useState(false)
  const [evaluando, setEvaluando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const reiniciarEntrevista = (nuevoCodigo?: string) => {
    if (nuevoCodigo !== undefined) {
      onCambiarCodigo(nuevoCodigo)
    }
    setTurnos([])
    setEvaluacion(null)
    setError(null)
    setMensajeDocente('')
  }

  const handleEnviarTurno = async (e: React.FormEvent) => {
    e.preventDefault()
    const limpio = mensajeDocente.trim()
    if (!limpio || !codigoEfectivo || enviandoTurno) return

    const historialApi: TurnoEntrevista[] = turnos.map(({ rol, contenido }) => ({
      rol,
      contenido,
    }))

    try {
      setEnviandoTurno(true)
      setError(null)
      const res = await enviarTurnoEntrevista({
        codigo_estudiante: codigoEfectivo,
        mensaje_docente: limpio,
        historial: historialApi,
      })

      setTurnos((prev) => [
        ...prev,
        { rol: 'docente', contenido: limpio },
        {
          rol: 'estudiante',
          contenido: res.respuesta_estudiante,
          estadoEmocional: res.estado_emocional_percibido,
          sugerenciaSutil: res.sugerencia_sutil_docente,
        },
      ])
      setMensajeDocente('')
      setEvaluacion(null)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Error al simular el turno de entrevista'
      setError(msg)
    } finally {
      setEnviandoTurno(false)
    }
  }

  const handleEvaluar = async () => {
    if (!codigoEfectivo || !puedeEvaluarEntrevista(turnos) || evaluando) return

    const historialApi: TurnoEntrevista[] = turnos.map(({ rol, contenido }) => ({
      rol,
      contenido,
    }))

    try {
      setEvaluando(true)
      setError(null)
      const res = await evaluarEntrevista({
        codigo_estudiante: codigoEfectivo,
        historial: historialApi,
      })
      setEvaluacion(res)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Error al evaluar la entrevista'
      setError(msg)
    } finally {
      setEvaluando(false)
    }
  }

  return (
    <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-12">
      {/* Columna Izquierda: Selector de estudiante + Chat por turnos */}
      <div className="space-y-5 lg:col-span-7">
        <section className="bento-card space-y-4 p-6">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <div className="flex-1">
              <label
                htmlFor="simulador-entrevista-estudiante"
                className="mb-1.5 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
              >
                Estudiante sintético para ensayar tutoría
              </label>
              <select
                id="simulador-entrevista-estudiante"
                value={codigoEfectivo}
                onChange={(e) => reiniciarEntrevista(e.target.value)}
                className={INPUT_CLASE}
              >
                {estudiantes.map((est) => (
                  <option key={est.codigo_estudiante} value={est.codigo_estudiante}>
                    {est.codigo_estudiante} · {est.asignatura} ({est.probabilidad_riesgo.toFixed(0)}%)
                  </option>
                ))}
              </select>
            </div>

            <button
              type="button"
              onClick={() => reiniciarEntrevista()}
              className="pressable inline-flex items-center justify-center gap-1.5 rounded-full bg-zinc-100 px-4 py-2.5 text-xs font-medium text-zinc-700 hover:bg-zinc-200 dark:bg-white/10 dark:text-zinc-200 dark:hover:bg-white/15"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Reiniciar entrevista</span>
            </button>
          </div>

          {estudianteActual && (
            <div className="rounded-2xl bg-zinc-50 p-3.5 text-xs dark:bg-white/[0.04]">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-zinc-900 dark:text-zinc-100">
                  {estudianteActual.codigo_estudiante} · {estudianteActual.asignatura} (Sem.{' '}
                  {estudianteActual.semestre})
                </span>
                <span
                  className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tabular-nums ${nivelRiesgoClase(
                    estudianteActual.nivel_riesgo,
                  )}`}
                >
                  {estudianteActual.probabilidad_riesgo.toFixed(1)}% ·{' '}
                  {nivelRiesgoEtiqueta(estudianteActual.nivel_riesgo)}
                </span>
              </div>
              <p className="mt-1.5 text-zinc-600 dark:text-zinc-400">
                Señal principal: {estudianteActual.factor_principal}
              </p>
            </div>
          )}
        </section>

        <section className="bento-card space-y-4 p-6">
          <div className="flex items-center justify-between gap-2 border-b border-black/5 pb-3 dark:border-white/10">
            <div className="flex items-center gap-2">
              <MessageCircle className="h-4 w-4 text-unipamplona-rojo" aria-hidden="true" />
              <h2 className="text-base font-semibold text-zinc-900 dark:text-[#F4F4F5]">
                Práctica de Entrevista Tutorial
              </h2>
            </div>
            <span className="text-xs tabular-nums text-zinc-500 dark:text-zinc-400">
              {Math.floor(turnos.length / 2)} intercambio(s)
            </span>
          </div>

          {turnos.length === 0 ? (
            <div className="rounded-2xl bg-zinc-50 p-4 text-xs leading-relaxed text-zinc-600 dark:bg-white/[0.04] dark:text-zinc-400">
              Inicia la conversación saludando al estudiante y abriendo un diálogo empático. La IA
              responderá en primera persona según las 11 variables reales de{' '}
              <strong>{codigoEfectivo || 'la cohorte'}</strong>.
            </div>
          ) : (
            <div className="max-h-96 space-y-3 overflow-y-auto pr-1">
              {turnos.map((t, idx) => (
                <div key={idx} className="space-y-1.5">
                  <div
                    className={`rounded-2xl p-3.5 text-xs leading-relaxed ${
                      t.rol === 'docente'
                        ? 'ml-8 bg-zinc-900 text-white dark:bg-white dark:text-zinc-900'
                        : 'mr-8 border border-black/5 bg-zinc-50 text-zinc-800 dark:border-white/10 dark:bg-white/[0.05] dark:text-zinc-200'
                    }`}
                  >
                    <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                      <span className="text-[11px] font-semibold uppercase tracking-wide opacity-75">
                        {t.rol === 'docente' ? 'Docente (Tú)' : `Estudiante ${codigoEfectivo}`}
                      </span>
                      {t.estadoEmocional && (
                        <span className="rounded-full bg-zinc-200/80 px-2 py-0.5 text-[10px] font-medium text-zinc-700 dark:bg-white/10 dark:text-zinc-300">
                          Estado: {t.estadoEmocional}
                        </span>
                      )}
                    </div>
                    <p>{t.contenido}</p>
                  </div>

                  {t.sugerenciaSutil && (
                    <p className="mr-8 px-2 text-[11px] italic text-teal-800 dark:text-teal-300">
                      Pista sutil: {t.sugerenciaSutil}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}

          {error && <ErrorCartel mensaje={error} />}

          <form onSubmit={handleEnviarTurno} className="space-y-3">
            <label htmlFor="entrevista-mensaje" className="sr-only">
              Mensaje del docente para el estudiante
            </label>
            <textarea
              id="entrevista-mensaje"
              rows={2}
              value={mensajeDocente}
              onChange={(e) => setMensajeDocente(e.target.value)}
              placeholder="Ej. Hola, gracias por venir. ¿Cómo te has sentido esta semana con la carga de la asignatura?"
              className={INPUT_CLASE}
            />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <button
                type="button"
                disabled={!configurado || !puedeEvaluarEntrevista(turnos) || evaluando || enviandoTurno}
                onClick={() => void handleEvaluar()}
                className="pressable inline-flex items-center gap-2 rounded-full border border-teal-300 bg-teal-50 px-4 py-2 text-xs font-semibold text-teal-900 hover:bg-teal-100 disabled:cursor-not-allowed disabled:opacity-50 dark:border-teal-400/30 dark:bg-teal-500/15 dark:text-teal-200 dark:hover:bg-teal-500/25 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-unipamplona-dorado"
              >
                <ClipboardCheck className="h-3.5 w-3.5" aria-hidden="true" />
                <span>
                  {evaluando ? 'Evaluando entrevista...' : 'Finalizar y evaluar entrevista'}
                </span>
              </button>

              <button
                type="submit"
                disabled={!configurado || enviandoTurno || evaluando || !mensajeDocente.trim()}
                className="pressable inline-flex items-center gap-2 rounded-full bg-unipamplona-rojo px-5 py-2 text-xs font-medium text-white shadow-xs hover:bg-[#962929] disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-unipamplona-dorado"
              >
                <Send className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{enviandoTurno ? 'Respondiendo...' : 'Enviar turno'}</span>
              </button>
            </div>
          </form>
        </section>
      </div>

      {/* Columna Derecha: Evaluación Estructurada */}
      <div className="space-y-5 lg:col-span-5">
        {!evaluacion && (
          <div className="bento-card p-8 text-center text-zinc-600 dark:text-[#A1A1AA]">
            <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-zinc-100 text-zinc-700 dark:bg-white/10 dark:text-zinc-300">
              <ClipboardCheck className="h-5 w-5" aria-hidden="true" />
            </span>
            <h2 className="mt-4 text-base font-semibold text-zinc-900 dark:text-[#F4F4F5]">
              Retroalimentación Tutorial
            </h2>
            <p className="mx-auto mt-1.5 max-w-xs text-xs leading-relaxed">
              Conversa al menos un turno con el estudiante y pulsa{' '}
              <strong className="text-zinc-900 dark:text-zinc-100">
                “Finalizar y evaluar entrevista”
              </strong>{' '}
              para recibir una evaluación respaldada por las guías RAG.
            </p>
          </div>
        )}

        {evaluacion && (
          <>
            <section className="bento-card space-y-4 p-6">
              <div className="flex items-center justify-between gap-3 border-b border-black/5 pb-3 dark:border-white/10">
                <div>
                  <h2 className="text-base font-semibold text-zinc-900 dark:text-[#F4F4F5]">
                    Evaluación Estructurada
                  </h2>
                  <p className="text-xs text-zinc-500 dark:text-zinc-400">
                    Caso {evaluacion.codigo_estudiante}
                  </p>
                </div>
                <span className="rounded-full border border-emerald-300 bg-emerald-50 px-3 py-1 text-xs font-bold tabular-nums text-emerald-900 dark:border-emerald-400/30 dark:bg-emerald-500/15 dark:text-emerald-200">
                  {evaluacion.puntaje_global} / 5
                </span>
              </div>

              <p className="text-xs leading-relaxed text-zinc-700 dark:text-zinc-300">
                {evaluacion.resumen_evaluacion}
              </p>

              {evaluacion.alertas_tono_punitivo.length > 0 && (
                <div className="rounded-2xl border border-amber-300/80 bg-amber-50 p-3.5 text-xs text-amber-950 dark:border-orange-400/30 dark:bg-orange-500/15 dark:text-orange-200">
                  <div className="mb-1 flex items-center gap-1.5 font-semibold">
                    <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
                    <span>Alertas de tono potencialmente punitivo</span>
                  </div>
                  <ul className="list-disc space-y-1 pl-4">
                    {evaluacion.alertas_tono_punitivo.map((alerta, idx) => (
                      <li key={idx}>{alerta}</li>
                    ))}
                  </ul>
                </div>
              )}

              {evaluacion.fortalezas_comunicativas.length > 0 && (
                <div className="space-y-1.5">
                  <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-emerald-800 dark:text-emerald-300">
                    <ThumbsUp className="h-3.5 w-3.5" aria-hidden="true" />
                    Fortalezas comunicativas
                  </h3>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-zinc-700 dark:text-zinc-300">
                    {evaluacion.fortalezas_comunicativas.map((f, idx) => (
                      <li key={idx}>{f}</li>
                    ))}
                  </ul>
                </div>
              )}

              {evaluacion.oportunidades_mejora.length > 0 && (
                <div className="space-y-1.5">
                  <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
                    <Lightbulb className="h-3.5 w-3.5" aria-hidden="true" />
                    Oportunidades de mejora
                  </h3>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-zinc-700 dark:text-zinc-300">
                    {evaluacion.oportunidades_mejora.map((o, idx) => (
                      <li key={idx}>{o}</li>
                    ))}
                  </ul>
                </div>
              )}

              {evaluacion.preguntas_sugeridas.length > 0 && (
                <div className="space-y-1.5">
                  <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-600 dark:text-zinc-400">
                    <HelpCircle className="h-3.5 w-3.5" aria-hidden="true" />
                    Preguntas recomendadas
                  </h3>
                  <ul className="space-y-1.5 text-xs text-zinc-700 dark:text-zinc-300">
                    {evaluacion.preguntas_sugeridas.map((p, idx) => (
                      <li
                        key={idx}
                        className="rounded-xl bg-zinc-50 px-3 py-2 dark:bg-white/[0.04]"
                      >
                        “{p}”
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </section>

            <FuentesRagChips fuentes={evaluacion.fuentes_rag} />
          </>
        )}
      </div>
    </div>
  )
}
