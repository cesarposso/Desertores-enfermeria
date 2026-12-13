// Cliente de API — Panel de Alerta Temprana
// Conecta con backend FastAPI en http://localhost:8173

const BASE_URL = 'http://localhost:8173'

// ── Paleta de Colores Centralizada (Universidad de Pamplona + Riesgos) ──────

export const COLORES_TEMA = {
  unipamplona: {
    rojo: '#AD3333',
    rojoDark: '#8F2424',
    rojoLight: '#FDF2F2',
    dorado: '#EBB21C',
    superficie: '#F0F0F0',
    texto: '#1F2937',
    textoSecundario: '#64748B',
    borde: '#E2E8F0',
    grid: '#F1F5F9',
    blanco: '#FFFFFF',
  },
  riesgo: {
    alto: '#C25E00',    // Ámbar profundo / ocre (nunca rojo institucional #AD3333)
    medio: '#475569',   // Azul pizarra
    bajo: '#059669',    // Esmeralda
    prioritarioVelocimetro: '#D96B43',
    preventivoVelocimetro: '#D97706',
    estableVelocimetro: '#059669',
    inactivoVelocimetro: '#E5E7EB',
  },
  modelos: {
    bosque: '#AD3333',         // Rojo institucional para el modelo recomendado
    regresion: '#475569',      // Pizarra
    arbol: '#94A3B8',          // Gris neutro
    difuso: '#0D9488',         // Verde azulado académico para conocimiento experto
  },
} as const

// ── Tipos ──────────────────────────────────────────────────────────────────

export type NivelRiesgo = 'alto' | 'medio' | 'bajo'
export type EstadoTutoria = 'pendiente' | 'citado'

export interface FactorCritico {
  factor: string
  peso_neto: number
  impacto_pct: number
  valor_actual: number
  descripcion: string
}

export interface EstudianteRiesgo {
  codigo_estudiante: string
  asignatura: string
  semestre: number
  probabilidad_riesgo: number
  nivel_riesgo: NivelRiesgo
  factor_principal: string
  factores_detalle: FactorCritico[]
  estado_tutoria: EstadoTutoria
  fecha_tutoria: string | null
  actualizado_en?: string | null
}

export interface EstudiantesRiesgoResponse {
  datos_sinteticos: boolean
  aviso_etico: string
  total: number
  estudiantes: EstudianteRiesgo[]
}

export interface MateriaCarga {
  asignatura: string
  semestre: number
  estudiantes_matriculados: number
  carga_promedio: number
  tasa_riesgo_pct: number
  asistencia_promedio_pct: number
  horas_estudio_promedio: number
}

export interface MetricaValor {
  mean: number
  std: number
}

export interface UmbralPreventivoDifuso {
  umbral: number
  recall: number
  precision: number
  f1: number
  accuracy: number
  estudiantes_marcados: number
}

export interface MetricasModeloDetalle {
  accuracy: MetricaValor
  f1: MetricaValor
  precision: MetricaValor
  recall: MetricaValor
  roc_auc: MetricaValor
  tipo?: string
  sin_entrenamiento?: boolean
  nota_metodologica?: string
  umbral_preventivo_35?: UmbralPreventivoDifuso
}

export interface MetricasModelos {
  mejor_modelo: string
  regresion_logistica: MetricasModeloDetalle
  arbol_decision: MetricasModeloDetalle
  bosque_aleatorio: MetricasModeloDetalle
  logica_difusa?: MetricasModeloDetalle | null
  datos_sinteticos: boolean
  aviso_etico: string
}

export interface SimuladorInput {
  asignatura: string
  nota_primer_parcial: number
  promedio_acumulado_cortes: number
  asistencia_pct: number
  repitente: number
  semestre: number
  carga_percibida: number
  horas_estudio_semana: number
  horas_sueno: number
  apoyo_economico_familiar: number
  trabajo_remunerado: number
  intencion_seguir: number
}

export interface ReglaDifusaActiva {
  id: string
  descripcion: string
  activacion: number
  consecuente: NivelRiesgo
}

export interface EvaluacionDifusa {
  probabilidad_difusa: number
  nivel_riesgo: NivelRiesgo
  reglas_activas: ReglaDifusaActiva[]
}

export interface SimuladorOutput {
  probabilidad_riesgo: number
  nivel_riesgo: NivelRiesgo
  mensaje_orientador: string
  factores_criticos: FactorCritico[]
  evaluacion_difusa?: EvaluacionDifusa | null
  datos_sinteticos: boolean
  aviso_etico: string
}

export interface FiltrosRiesgo {
  asignatura?: string
  nivel_riesgo?: NivelRiesgo
  estado_tutoria?: EstadoTutoria
}

export interface ActualizarTutoriaPayload {
  estado: EstadoTutoria
  fecha?: string
}

// ── Tipos del Módulo Asistente IA (Copiloto + Simulador de Entrevista) ─────

export type HorizonteIntervencion = 'esta_semana' | 'proximo_corte' | 'seguimiento_semestre'
export type ResponsableIntervencion = 'docente' | 'estudiante' | 'bienestar_universitario' | 'conjunto'

export interface FuenteRAG {
  id_documento: string
  titulo: string
  seccion: string
  fragmento: string
  similitud: number
}

export interface TrazaHerramienta {
  herramienta: string
  argumentos: string
  resumen_resultado: string
}

export interface EstadoAsistente {
  configurado: boolean
  proveedor: string
  modelo_chat: string
  modelo_embeddings: string
  documentos_rag: number
  chunks_rag: number
  orquestador: string
  mcp_disponible: boolean
  mensaje: string
}

export interface MensajeHistorialAsistente {
  rol: 'docente' | 'asistente'
  contenido: string
}

export interface ConsultaAsistentePayload {
  mensaje: string
  codigo_estudiante?: string
  historial?: MensajeHistorialAsistente[]
}

export interface AccionIntervencion {
  horizonte: HorizonteIntervencion
  accion: string
  responsable: ResponsableIntervencion
  justificacion: string
}

export interface PlanTutoriaEstructurado {
  resumen_situacion: string
  nivel_prioridad: NivelRiesgo
  enfoque_conversacion: string
  acciones_priorizadas: AccionIntervencion[]
  preguntas_apertura_entrevista: string[]
  rutas_institucionales: string[]
  criterio_seguimiento: string
}

export interface RespuestaAsistente {
  respuesta_texto: string
  plan_tutoria: PlanTutoriaEstructurado | null
  codigo_estudiante: string | null
  herramientas_usadas: TrazaHerramienta[]
  fuentes_rag: FuenteRAG[]
  auditoria_etica_aprobada: boolean
  reintentos_eticos: number
  datos_sinteticos: boolean
  aviso_etico: string
}

export interface TurnoEntrevista {
  rol: 'docente' | 'estudiante'
  contenido: string
}

export interface SimularEntrevistaTurnoPayload {
  codigo_estudiante: string
  mensaje_docente: string
  historial: TurnoEntrevista[]
}

export interface SimularEntrevistaTurnoResponse {
  codigo_estudiante: string
  respuesta_estudiante: string
  estado_emocional_percibido: string
  sugerencia_sutil_docente: string | null
  datos_sinteticos: boolean
  aviso_etico: string
}

export interface EvaluarEntrevistaPayload {
  codigo_estudiante: string
  historial: TurnoEntrevista[]
}

export interface EvaluacionEntrevistaResponse {
  codigo_estudiante: string
  puntaje_global: number
  resumen_evaluacion: string
  fortalezas_comunicativas: string[]
  oportunidades_mejora: string[]
  alertas_tono_punitivo: string[]
  preguntas_sugeridas: string[]
  fuentes_rag: FuenteRAG[]
  datos_sinteticos: boolean
  aviso_etico: string
}

// ── Fetch interno ──────────────────────────────────────────────────────────

async function fetchApi<T>(url: string, opciones?: RequestInit): Promise<T> {
  const response = await fetch(BASE_URL + url, {
    headers: { 'Content-Type': 'application/json' },
    ...opciones,
  })
  if (!response.ok) {
    const texto = await response.text()
    try {
      const parsed = JSON.parse(texto) as { detail?: string }
      if (parsed?.detail) {
        throw new Error(parsed.detail)
      }
    } catch (err) {
      if (err instanceof Error && err.message !== texto && !texto.startsWith('{')) {
        throw err
      }
      if (err instanceof Error && texto.includes('"detail"')) {
        throw err
      }
    }
    throw new Error(`Error ${response.status}: ${texto}`)
  }
  return response.json() as Promise<T>
}

// ── Funciones públicas ─────────────────────────────────────────────────────

export async function obtenerEstudiantesRiesgo(
  filtros?: FiltrosRiesgo,
): Promise<EstudianteRiesgo[]> {
  const params = new URLSearchParams()
  if (filtros?.asignatura) params.set('asignatura', filtros.asignatura)
  if (filtros?.nivel_riesgo) params.set('nivel_riesgo', filtros.nivel_riesgo)
  if (filtros?.estado_tutoria) params.set('estado_tutoria', filtros.estado_tutoria)
  const query = params.toString() ? `?${params.toString()}` : ''
  const data = await fetchApi<EstudiantesRiesgoResponse>(`/api/estudiantes/riesgo${query}`)
  return data.estudiantes
}

export async function actualizarTutoria(
  codigo: string,
  payload: ActualizarTutoriaPayload,
): Promise<EstudianteRiesgo> {
  return fetchApi<EstudianteRiesgo>(`/api/estudiantes/${codigo}/tutoria`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  })
}

export async function obtenerCargaMaterias(): Promise<MateriaCarga[]> {
  return fetchApi<MateriaCarga[]>('/api/materias/carga')
}

export async function obtenerMetricasModelos(): Promise<MetricasModelos> {
  return fetchApi<MetricasModelos>('/api/modelo/metricas')
}

export async function simularRiesgo(input: SimuladorInput): Promise<SimuladorOutput> {
  return fetchApi<SimuladorOutput>('/api/predecir', {
    method: 'POST',
    body: JSON.stringify(input),
  })
}

export async function obtenerEstadoAsistente(): Promise<EstadoAsistente> {
  return fetchApi<EstadoAsistente>('/api/asistente/estado')
}

export async function consultarAsistente(
  payload: ConsultaAsistentePayload,
): Promise<RespuestaAsistente> {
  return fetchApi<RespuestaAsistente>('/api/asistente/consultar', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function enviarTurnoEntrevista(
  payload: SimularEntrevistaTurnoPayload,
): Promise<SimularEntrevistaTurnoResponse> {
  return fetchApi<SimularEntrevistaTurnoResponse>('/api/asistente/simular-entrevista/turno', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export async function evaluarEntrevista(
  payload: EvaluarEntrevistaPayload,
): Promise<EvaluacionEntrevistaResponse> {
  return fetchApi<EvaluacionEntrevistaResponse>('/api/asistente/simular-entrevista/evaluar', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

// ── Helpers de UI ──────────────────────────────────────────────────────────

/** Devuelve clases Tailwind de texto, fondo y borde según nivel de riesgo.
 *  Nunca incluye clases rojas institucionales para no confundir alerta con marca. */
export function nivelRiesgoClase(nivel: NivelRiesgo): string {
  const mapa: Record<NivelRiesgo, string> = {
    alto: 'text-amber-900 bg-amber-50 border-amber-300 dark:text-orange-200 dark:bg-orange-500/15 dark:border-orange-400/30',
    medio: 'text-slate-700 bg-slate-100 border-slate-300 dark:text-amber-200 dark:bg-amber-500/15 dark:border-amber-400/30',
    bajo: 'text-emerald-800 bg-emerald-50 border-emerald-300 dark:text-emerald-200 dark:bg-emerald-500/15 dark:border-emerald-400/30',
  }
  return (
    mapa[nivel] ||
    'text-slate-700 bg-slate-100 border-slate-300 dark:text-zinc-200 dark:bg-zinc-800 dark:border-zinc-700'
  )
}

/** Etiqueta legible para el nivel de riesgo (no alarmista). */
export function nivelRiesgoEtiqueta(nivel: NivelRiesgo): string {
  const mapa: Record<NivelRiesgo, string> = {
    alto: 'Acompañamiento prioritario',
    medio: 'Seguimiento preventivo',
    bajo: 'Estable',
  }
  return mapa[nivel] || nivel
}

/** Formateo amigable del nombre de modelo */
export function formatearNombreModelo(modelo: string): string {
  const mapa: Record<string, string> = {
    bosque_aleatorio: 'Bosque Aleatorio (Random Forest)',
    regresion_logistica: 'Regresión Logística',
    arbol_decision: 'Árbol de Decisión',
    logica_difusa: 'Lógica Difusa (Mamdani)',
  }
  return mapa[modelo] || modelo
}
