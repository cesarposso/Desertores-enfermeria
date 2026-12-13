import type {
  HorizonteIntervencion,
  ResponsableIntervencion,
  TurnoEntrevista,
} from '../api/cliente'

export type ModoAsistente = 'copiloto' | 'entrevista'

const CODIGO_ESTUDIANTE_RE = /^ENF-\d{3}$/

export function esCodigoEstudianteValido(codigo: string): boolean {
  return CODIGO_ESTUDIANTE_RE.test(codigo.trim().toUpperCase())
}

export function parsearParametrosAsistente(search: string): {
  codigoEstudiante: string
  modo: ModoAsistente
} {
  const params = new URLSearchParams(search)
  const rawCodigo = (params.get('estudiante') || '').trim().toUpperCase()
  const rawModo = (params.get('modo') || '').trim().toLowerCase()

  return {
    codigoEstudiante: esCodigoEstudianteValido(rawCodigo) ? rawCodigo : '',
    modo: rawModo === 'entrevista' ? 'entrevista' : 'copiloto',
  }
}

export function etiquetaHorizonte(horizonte: HorizonteIntervencion): string {
  const mapa: Record<HorizonteIntervencion, string> = {
    esta_semana: 'Esta semana',
    proximo_corte: 'Próximo corte',
    seguimiento_semestre: 'Seguimiento semestral',
  }
  return mapa[horizonte] || horizonte
}

export function etiquetaResponsable(responsable: ResponsableIntervencion): string {
  const mapa: Record<ResponsableIntervencion, string> = {
    docente: 'Docente',
    estudiante: 'Estudiante',
    bienestar_universitario: 'Bienestar Universitario',
    conjunto: 'Acuerdo conjunto',
  }
  return mapa[responsable] || responsable
}

export function puedeEvaluarEntrevista(historial: TurnoEntrevista[]): boolean {
  const tieneDocente = historial.some((t) => t.rol === 'docente')
  const tieneEstudiante = historial.some((t) => t.rol === 'estudiante')
  return historial.length >= 2 && tieneDocente && tieneEstudiante
}
