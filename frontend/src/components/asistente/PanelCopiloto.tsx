import { useState } from 'react'
import {
  consultarAsistente,
  nivelRiesgoClase,
  nivelRiesgoEtiqueta,
} from '../../api/cliente'
import type {
  EstudianteRiesgo,
  MensajeHistorialAsistente,
  RespuestaAsistente,
} from '../../api/cliente'
import {
  etiquetaHorizonte,
  etiquetaResponsable,
} from '../../utils/asistenteHelpers'
import ErrorCartel from '../ErrorCartel'
import FuentesRagChips from './FuentesRagChips'
import {
  Send,
  Sparkles,
  Wrench,
  ChevronDown,
  ShieldCheck,
  MessageSquareQuote,
  Compass,
  CheckCircle2,
  ListChecks,
} from 'lucide-react'

interface Props {
  estudiantes: EstudianteRiesgo[]
  codigoSeleccionado: string
  onCambiarCodigo: (codigo: string) => void
  configurado: boolean
}

const INPUT_CLASE =
  'w-full rounded-2xl border border-black/10 bg-zinc-50/70 px-3.5 py-2.5 text-sm text-zinc-800 transition-colors focus:border-unipamplona-rojo focus:bg-white focus:outline-none focus:ring-2 focus:ring-unipamplona-dorado dark:border-white/10 dark:bg-[#27272A] dark:text-zinc-100 dark:focus:bg-[#27272A]'

export default function PanelCopiloto({
  estudiantes,
  codigoSeleccionado,
  onCambiarCodigo,
  configurado,
}: Props) {
  const [mensaje, setMensaje] = useState('')
  const [historial, setHistorial] = useState<MensajeHistorialAsistente[]>([])
  const [respuesta, setRespuesta] = useState<RespuestaAsistente | null>(null)
  const [cargando, setCargando] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [toolsAbiertas, setToolsAbiertas] = useState(false)

  const estudianteActual = estudiantes.find(
    (e) => e.codigo_estudiante === codigoSeleccionado,
  )

  const sugerencias = codigoSeleccionado
    ? [
        `Prepara un plan de acompañamiento preventivo para ${codigoSeleccionado}.`,
        `Simula qué ocurre con el riesgo de ${codigoSeleccionado} si sube su asistencia al 85% y duerme 7 horas.`,
        `¿Qué estrategias pedagógicas recomiendas para ${estudianteActual?.asignatura || 'su asignatura'}?`,
      ]
    : [
        '¿Qué asignaturas muestran mayor sobrecarga y qué estrategias formativas sugieres?',
        'Prepara un plan de acompañamiento para ENF-002 considerando su situación actual.',
        '¿Cómo abordar en tutoría a un estudiante con baja asistencia y trabajo remunerado?',
      ]

  const enviarConsulta = async (textoAEnviar: string) => {
    const limpio = textoAEnviar.trim()
    if (limpio.length < 3 || cargando) return

    try {
      setCargando(true)
      setError(null)
      const res = await consultarAsistente({
        mensaje: limpio,
        codigo_estudiante: codigoSeleccionado || undefined,
        historial,
      })
      setHistorial((prev) => [
        ...prev,
        { rol: 'docente', contenido: limpio },
        { rol: 'asistente', contenido: res.respuesta_texto },
      ])
      setRespuesta(res)
      setMensaje('')
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Error al consultar el Copiloto IA'
      setError(msg)
    } finally {
      setCargando(false)
    }
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    void enviarConsulta(mensaje)
  }

  return (
    <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-12">
      {/* Columna Izquierda: Contexto, sugerencias e hilo de consulta */}
      <div className="space-y-5 lg:col-span-6">
        <section className="bento-card space-y-4 p-6">
          <div>
            <label
              htmlFor="copiloto-estudiante"
              className="mb-1.5 block text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              Estudiante de referencia (opcional)
            </label>
            <select
              id="copiloto-estudiante"
              value={codigoSeleccionado}
              onChange={(e) => onCambiarCodigo(e.target.value)}
              className={INPUT_CLASE}
            >
              <option value="">Consulta general de cohorte o asignaturas</option>
              {estudiantes.map((est) => (
                <option key={est.codigo_estudiante} value={est.codigo_estudiante}>
                  {est.codigo_estudiante} · {est.asignatura} ({est.probabilidad_riesgo.toFixed(0)}%)
                </option>
              ))}
            </select>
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
                Factor principal: {estudianteActual.factor_principal}
              </p>
            </div>
          )}

          <div>
            <p className="mb-2 text-xs font-medium text-zinc-600 dark:text-zinc-400">
              Consultas sugeridas
            </p>
            <div className="flex flex-wrap gap-2">
              {sugerencias.map((sug) => (
                <button
                  key={sug}
                  type="button"
                  disabled={!configurado || cargando}
                  onClick={() => void enviarConsulta(sug)}
                  className="pressable rounded-2xl border border-black/10 bg-zinc-50 px-3 py-1.5 text-left text-xs text-zinc-700 hover:bg-zinc-100 disabled:cursor-not-allowed disabled:opacity-50 dark:border-white/10 dark:bg-white/[0.04] dark:text-zinc-300 dark:hover:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-unipamplona-dorado"
                >
                  {sug}
                </button>
              ))}
            </div>
          </div>
        </section>

        {/* Hilo conversacional + Formulario */}
        <section className="bento-card space-y-4 p-6">
          <h2 className="text-base font-semibold text-zinc-900 dark:text-[#F4F4F5]">
            Diálogo con el Copiloto
          </h2>

          {historial.length === 0 ? (
            <div className="rounded-2xl bg-zinc-50 p-4 text-xs leading-relaxed text-zinc-600 dark:bg-white/[0.04] dark:text-zinc-400">
              Escribe una consulta para analizar datos reales del estudiante, simular escenarios{' '}
              <em>what-if</em> y generar un plan estructurado basado en las guías pedagógicas.
            </div>
          ) : (
            <div className="max-h-80 space-y-3 overflow-y-auto pr-1">
              {historial.map((item, idx) => (
                <div
                  key={idx}
                  className={`rounded-2xl p-3.5 text-xs leading-relaxed ${
                    item.rol === 'docente'
                      ? 'ml-6 bg-zinc-900 text-white dark:bg-white dark:text-zinc-900'
                      : 'mr-6 bg-zinc-50 text-zinc-800 dark:bg-white/[0.05] dark:text-zinc-200'
                  }`}
                >
                  <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wide opacity-70">
                    {item.rol === 'docente' ? 'Docente' : 'Copiloto Pedagógico'}
                  </span>
                  <p className="whitespace-pre-line">{item.contenido}</p>
                </div>
              ))}
            </div>
          )}

          {error && <ErrorCartel mensaje={error} />}

          <form onSubmit={handleSubmit} className="space-y-3">
            <label htmlFor="copiloto-input" className="sr-only">
              Pregunta para el Copiloto de Tutoría
            </label>
            <textarea
              id="copiloto-input"
              rows={3}
              value={mensaje}
              onChange={(e) => setMensaje(e.target.value)}
              placeholder="Ej. Prepara un plan de acompañamiento para ENF-002 o simula mejoras de asistencia..."
              className={INPUT_CLASE}
            />
            <div className="flex items-center justify-between gap-3">
              {historial.length > 0 ? (
                <button
                  type="button"
                  onClick={() => {
                    setHistorial([])
                    setRespuesta(null)
                    setError(null)
                  }}
                  className="pressable rounded-full bg-zinc-100 px-3.5 py-2 text-xs font-medium text-zinc-700 hover:bg-zinc-200 dark:bg-white/10 dark:text-zinc-200 dark:hover:bg-white/15"
                >
                  Limpiar hilo
                </button>
              ) : (
                <span className="text-xs text-zinc-500 dark:text-zinc-400">
                  Orquestación Analista → Consejero → Auditor
                </span>
              )}

              <button
                type="submit"
                disabled={!configurado || cargando || mensaje.trim().length < 3}
                className="pressable inline-flex items-center gap-2 rounded-full bg-unipamplona-rojo px-5 py-2 text-xs font-medium text-white shadow-xs hover:bg-[#962929] disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-unipamplona-dorado"
              >
                <Send className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{cargando ? 'Analizando...' : 'Consultar Copiloto'}</span>
              </button>
            </div>
          </form>
        </section>
      </div>

      {/* Columna Derecha: Plan Estructurado, Herramientas y Fuentes RAG */}
      <div className="space-y-5 lg:col-span-6">
        {!respuesta && (
          <div className="bento-card p-8 text-center text-zinc-600 dark:text-[#A1A1AA]">
            <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-zinc-100 text-zinc-700 dark:bg-white/10 dark:text-zinc-300">
              <Sparkles className="h-5 w-5" aria-hidden="true" />
            </span>
            <h2 className="mt-4 text-base font-semibold text-zinc-900 dark:text-[#F4F4F5]">
              Plan de Acompañamiento y Trazabilidad
            </h2>
            <p className="mx-auto mt-1.5 max-w-sm text-xs leading-relaxed">
              Aquí aparecerán el plan de tutoría estructurado, las herramientas reales consultadas
              por el Analista y las guías pedagógicas recuperadas vía RAG.
            </p>
          </div>
        )}

        {respuesta && (
          <>
            {/* Estado de Auditoría Ética */}
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-emerald-200/80 bg-emerald-50/70 px-4 py-2.5 text-xs text-emerald-900 dark:border-emerald-400/25 dark:bg-emerald-500/15 dark:text-emerald-200">
              <span className="inline-flex items-center gap-1.5 font-medium">
                <ShieldCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
                {respuesta.auditoria_etica_aprobada
                  ? 'Auditoría ética no punitiva aprobada'
                  : 'Revisión ética manual sugerida'}
              </span>
              {respuesta.reintentos_eticos > 0 && (
                <span className="tabular-nums opacity-85">
                  Reescritura preventiva aplicada ({respuesta.reintentos_eticos})
                </span>
              )}
            </div>

            {/* Plan de Tutoría Estructurado */}
            {respuesta.plan_tutoria && (
              <section className="bento-card space-y-4 p-6">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-black/5 pb-3 dark:border-white/10">
                  <div className="flex items-center gap-2">
                    <ListChecks className="h-4 w-4 text-unipamplona-rojo" aria-hidden="true" />
                    <h2 className="text-base font-semibold text-zinc-900 dark:text-[#F4F4F5]">
                      Plan de Acompañamiento Estructurado
                    </h2>
                  </div>
                  <span
                    className={`rounded-full border px-3 py-0.5 text-xs font-semibold ${nivelRiesgoClase(
                      respuesta.plan_tutoria.nivel_prioridad,
                    )}`}
                  >
                    {nivelRiesgoEtiqueta(respuesta.plan_tutoria.nivel_prioridad)}
                  </span>
                </div>

                <div className="space-y-2 text-xs leading-relaxed text-zinc-700 dark:text-zinc-300">
                  <p>{respuesta.plan_tutoria.resumen_situacion}</p>
                  <div className="rounded-2xl bg-zinc-50 p-3 dark:bg-white/[0.04]">
                    <span className="font-semibold text-zinc-900 dark:text-zinc-100">
                      Enfoque de conversación:{' '}
                    </span>
                    {respuesta.plan_tutoria.enfoque_conversacion}
                  </div>
                </div>

                {respuesta.plan_tutoria.acciones_priorizadas.length > 0 && (
                  <div className="space-y-2">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-zinc-500 dark:text-zinc-400">
                      Acciones priorizadas
                    </h3>
                    <div className="space-y-2">
                      {respuesta.plan_tutoria.acciones_priorizadas.map((acc, idx) => (
                        <div
                          key={idx}
                          className="rounded-2xl border border-black/5 bg-zinc-50/80 p-3 text-xs dark:border-white/10 dark:bg-white/[0.04]"
                        >
                          <div className="mb-1 flex flex-wrap items-center gap-1.5">
                            <span className="rounded-full bg-zinc-200 px-2 py-0.5 text-[11px] font-semibold text-zinc-800 dark:bg-white/10 dark:text-zinc-200">
                              {etiquetaHorizonte(acc.horizonte)}
                            </span>
                            <span className="rounded-full border border-black/10 px-2 py-0.5 text-[11px] font-medium text-zinc-600 dark:border-white/15 dark:text-zinc-300">
                              {etiquetaResponsable(acc.responsable)}
                            </span>
                          </div>
                          <p className="font-medium text-zinc-900 dark:text-zinc-100">{acc.accion}</p>
                          <p className="mt-0.5 text-zinc-600 dark:text-zinc-400">
                            {acc.justificacion}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {respuesta.plan_tutoria.preguntas_apertura_entrevista.length > 0 && (
                  <div className="space-y-1.5">
                    <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-500 dark:text-zinc-400">
                      <MessageSquareQuote className="h-3.5 w-3.5" aria-hidden="true" />
                      Preguntas sugeridas de apertura
                    </h3>
                    <ul className="space-y-1.5 text-xs text-zinc-700 dark:text-zinc-300">
                      {respuesta.plan_tutoria.preguntas_apertura_entrevista.map((p, idx) => (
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

                {respuesta.plan_tutoria.rutas_institucionales.length > 0 && (
                  <div className="space-y-1.5">
                    <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-500 dark:text-zinc-400">
                      <Compass className="h-3.5 w-3.5" aria-hidden="true" />
                      Rutas institucionales
                    </h3>
                    <div className="flex flex-wrap gap-1.5">
                      {respuesta.plan_tutoria.rutas_institucionales.map((ruta, idx) => (
                        <span
                          key={idx}
                          className="rounded-full border border-black/10 bg-white px-3 py-1 text-xs font-medium text-zinc-700 dark:border-white/15 dark:bg-white/5 dark:text-zinc-200"
                        >
                          {ruta}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex items-start gap-2 rounded-2xl bg-emerald-50/70 p-3 text-xs text-emerald-950 dark:bg-emerald-500/10 dark:text-emerald-200">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                  <div>
                    <span className="font-semibold">Criterio de seguimiento: </span>
                    {respuesta.plan_tutoria.criterio_seguimiento}
                  </div>
                </div>
              </section>
            )}

            {/* Acordeón de Herramientas consultadas */}
            {respuesta.herramientas_usadas.length > 0 && (
              <section className="bento-card p-5">
                <button
                  type="button"
                  aria-expanded={toolsAbiertas}
                  onClick={() => setToolsAbiertas((prev) => !prev)}
                  className="flex w-full items-center justify-between gap-2 text-left text-sm font-semibold text-zinc-900 dark:text-[#F4F4F5] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-unipamplona-dorado"
                >
                  <span className="flex items-center gap-2">
                    <Wrench className="h-4 w-4 text-zinc-600 dark:text-zinc-300" aria-hidden="true" />
                    <span>
                      Herramientas consultadas ({respuesta.herramientas_usadas.length})
                    </span>
                  </span>
                  <ChevronDown
                    className={`h-4 w-4 transition-transform ${toolsAbiertas ? 'rotate-180' : ''}`}
                    aria-hidden="true"
                  />
                </button>

                {toolsAbiertas && (
                  <div className="mt-3 space-y-2 border-t border-black/5 pt-3 dark:border-white/10">
                    {respuesta.herramientas_usadas.map((t, idx) => (
                      <div
                        key={idx}
                        className="rounded-2xl bg-zinc-50 p-3 text-xs dark:bg-white/[0.04]"
                      >
                        <p className="font-semibold text-zinc-900 dark:text-zinc-100">
                          {t.herramienta}
                        </p>
                        <p className="mt-0.5 break-all font-mono text-[11px] text-zinc-500 dark:text-zinc-400">
                          {t.argumentos}
                        </p>
                        <p className="mt-1 text-zinc-700 dark:text-zinc-300">
                          {t.resumen_resultado}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            )}

            <FuentesRagChips fuentes={respuesta.fuentes_rag} />
          </>
        )}
      </div>
    </div>
  )
}
