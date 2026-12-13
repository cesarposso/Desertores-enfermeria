import { describe, it, expect } from 'vitest'
import {
  esCodigoEstudianteValido,
  etiquetaHorizonte,
  etiquetaResponsable,
  parsearParametrosAsistente,
  puedeEvaluarEntrevista,
} from './asistenteHelpers'

describe('asistenteHelpers', () => {
  it('valida códigos anónimos ENF-XXX correctamente', () => {
    expect(esCodigoEstudianteValido('ENF-001')).toBe(true)
    expect(esCodigoEstudianteValido('enf-150')).toBe(true)
    expect(esCodigoEstudianteValido('ENF-99')).toBe(false)
    expect(esCodigoEstudianteValido('ABC-001')).toBe(false)
  })

  it('parsea query params estudiante y modo de forma segura', () => {
    expect(parsearParametrosAsistente('?estudiante=enf-012&modo=entrevista')).toEqual({
      codigoEstudiante: 'ENF-012',
      modo: 'entrevista',
    })
    expect(parsearParametrosAsistente('?estudiante=invalido&modo=otro')).toEqual({
      codigoEstudiante: '',
      modo: 'copiloto',
    })
  })

  it('devuelve etiquetas legibles para horizonte y responsable', () => {
    expect(etiquetaHorizonte('esta_semana')).toBe('Esta semana')
    expect(etiquetaResponsable('bienestar_universitario')).toBe('Bienestar Universitario')
  })

  it('habilita evaluación solo cuando existe al menos un intercambio completo', () => {
    expect(puedeEvaluarEntrevista([])).toBe(false)
    expect(puedeEvaluarEntrevista([{ rol: 'docente', contenido: 'Hola' }])).toBe(false)
    expect(
      puedeEvaluarEntrevista([
        { rol: 'docente', contenido: 'Hola, ¿cómo vas?' },
        { rol: 'estudiante', contenido: 'Bien profe, con algo de carga.' },
      ]),
    ).toBe(true)
  })
})
