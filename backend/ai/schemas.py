"""Esquemas Pydantic v2 para Copiloto de Tutoría, Simulador de Entrevista, RAG y Auditoría."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from backend.schemas import AVISO_SINTETICO


class FuenteRAG(BaseModel):
    id_documento: str = Field(..., description="Nombre del archivo fuente en conocimiento/")
    titulo: str = Field(..., description="Título principal del documento")
    seccion: str = Field(..., description="Sección específica recuperada")
    fragmento: str = Field(..., description="Extracto del contenido recuperado")
    similitud: float = Field(..., ge=-1.0, le=1.0, description="Similitud coseno en [-1, 1]")


class TrazaHerramienta(BaseModel):
    herramienta: str = Field(..., description="Nombre de la herramienta ejecutada")
    argumentos: str = Field(..., description="Resumen de argumentos enviados")
    resumen_resultado: str = Field(..., description="Resumen breve del resultado obtenido")


class EstadoAsistenteResponse(BaseModel):
    configurado: bool
    proveedor: str = "google-genai"
    modelo_chat: str
    modelo_embeddings: str
    documentos_rag: int
    chunks_rag: int
    orquestador: str = "langgraph"
    mcp_disponible: bool
    mensaje: str


# ── Copiloto de Tutoría Preventiva (Opción A) ─────────────────────────────────


class MensajeHistorial(BaseModel):
    rol: Literal["docente", "asistente"]
    contenido: str = Field(..., min_length=1, max_length=2000)


class ConsultaAsistenteRequest(BaseModel):
    mensaje: str = Field(..., min_length=3, max_length=2000, description="Pregunta o solicitud del docente")
    codigo_estudiante: Optional[str] = Field(
        default=None,
        pattern=r"^ENF-\d{3}$",
        description="Código anónimo opcional del estudiante (ej. ENF-001)",
    )
    historial: List[MensajeHistorial] = Field(default_factory=list, max_length=12)


class AccionIntervencion(BaseModel):
    horizonte: Literal["esta_semana", "proximo_corte", "seguimiento_semestre"]
    accion: str = Field(..., min_length=5, max_length=400)
    responsable: Literal["docente", "estudiante", "bienestar_universitario", "conjunto"]
    justificacion: str = Field(..., min_length=5, max_length=400)


class PlanTutoriaEstructurado(BaseModel):
    resumen_situacion: str = Field(..., min_length=10, max_length=800)
    nivel_prioridad: Literal["alto", "medio", "bajo"]
    enfoque_conversacion: str = Field(..., min_length=10, max_length=600)
    acciones_priorizadas: List[AccionIntervencion] = Field(default_factory=list, max_length=6)
    preguntas_apertura_entrevista: List[str] = Field(default_factory=list, max_length=5)
    rutas_institucionales: List[str] = Field(default_factory=list, max_length=5)
    criterio_seguimiento: str = Field(..., min_length=5, max_length=500)


class RespuestaAsistenteResponse(BaseModel):
    respuesta_texto: str
    plan_tutoria: Optional[PlanTutoriaEstructurado] = None
    codigo_estudiante: Optional[str] = None
    herramientas_usadas: List[TrazaHerramienta] = Field(default_factory=list)
    fuentes_rag: List[FuenteRAG] = Field(default_factory=list)
    auditoria_etica_aprobada: bool = True
    reintentos_eticos: int = 0
    datos_sinteticos: bool = True
    aviso_etico: str = AVISO_SINTETICO


# ── Simulador de Entrevista Tutorial + Evaluador (Opción C) ──────────────────


class TurnoEntrevista(BaseModel):
    rol: Literal["docente", "estudiante"]
    contenido: str = Field(..., min_length=1, max_length=2000)


class SimularEntrevistaTurnoRequest(BaseModel):
    codigo_estudiante: str = Field(..., pattern=r"^ENF-\d{3}$")
    mensaje_docente: str = Field(..., min_length=1, max_length=2000)
    historial: List[TurnoEntrevista] = Field(default_factory=list, max_length=30)


class SimularEntrevistaTurnoResponse(BaseModel):
    codigo_estudiante: str
    respuesta_estudiante: str = Field(..., min_length=1, max_length=1500)
    estado_emocional_percibido: str = Field(..., min_length=2, max_length=120)
    sugerencia_sutil_docente: Optional[str] = Field(default=None, max_length=300)
    datos_sinteticos: bool = True
    aviso_etico: str = AVISO_SINTETICO


class EvaluarEntrevistaRequest(BaseModel):
    codigo_estudiante: str = Field(..., pattern=r"^ENF-\d{3}$")
    historial: List[TurnoEntrevista] = Field(..., min_length=2, max_length=40)


class EvaluacionEntrevistaResponse(BaseModel):
    codigo_estudiante: str
    puntaje_global: int = Field(..., ge=1, le=5)
    resumen_evaluacion: str = Field(..., min_length=10, max_length=900)
    fortalezas_comunicativas: List[str] = Field(default_factory=list, max_length=6)
    oportunidades_mejora: List[str] = Field(default_factory=list, max_length=6)
    alertas_tono_punitivo: List[str] = Field(default_factory=list, max_length=6)
    preguntas_sugeridas: List[str] = Field(default_factory=list, max_length=5)
    fuentes_rag: List[FuenteRAG] = Field(default_factory=list)
    datos_sinteticos: bool = True
    aviso_etico: str = AVISO_SINTETICO
