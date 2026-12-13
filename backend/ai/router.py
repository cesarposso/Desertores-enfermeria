"""Router FastAPI para el módulo de IA Generativa (/api/asistente/*)."""

import importlib.util
from fastapi import APIRouter, HTTPException, status

from backend.ai.agent import (
    ejecutar_copiloto,
    ejecutar_turno_entrevista,
    evaluar_entrevista,
)
from backend.ai.config import (
    AsistenteConfigError,
    AsistenteProviderError,
    AsistenteQuotaError,
    get_ai_config,
    is_ai_configured,
)
from backend.ai.rag import contar_documentos_y_chunks
from backend.ai.schemas import (
    ConsultaAsistenteRequest,
    EstadoAsistenteResponse,
    EvaluacionEntrevistaResponse,
    EvaluarEntrevistaRequest,
    RespuestaAsistenteResponse,
    SimularEntrevistaTurnoRequest,
    SimularEntrevistaTurnoResponse,
)

router = APIRouter(prefix="/api/asistente", tags=["Asistente IA"])


def _traducir_http(exc: Exception) -> HTTPException:
    if isinstance(exc, AsistenteConfigError):
        return HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    if isinstance(exc, AsistenteQuotaError):
        return HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc))
    if isinstance(exc, LookupError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, AsistenteProviderError):
        return HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


@router.get(
    "/estado",
    response_model=EstadoAsistenteResponse,
    summary="Estado de configuración del Asistente IA y base RAG",
)
def obtener_estado_asistente():
    cfg = get_ai_config()
    configurado = is_ai_configured(cfg)
    n_docs, n_chunks = contar_documentos_y_chunks(cfg.knowledge_dir)
    mcp_ok = importlib.util.find_spec("mcp.server.mcpserver") is not None

    mensaje = (
        "Asistente IA listo con Gemini, LangGraph y base de conocimiento RAG."
        if configurado
        else "Falta configurar GEMINI_API_KEY en el archivo .env en la raíz del proyecto."
    )

    return EstadoAsistenteResponse(
        configurado=configurado,
        modelo_chat=cfg.chat_model,
        modelo_embeddings=cfg.embedding_model,
        documentos_rag=n_docs,
        chunks_rag=n_chunks,
        orquestador="langgraph",
        mcp_disponible=mcp_ok,
        mensaje=mensaje,
    )


@router.post(
    "/consultar",
    response_model=RespuestaAsistenteResponse,
    summary="Consultar al Copiloto de Tutoría Preventiva",
)
def consultar_copiloto(payload: ConsultaAsistenteRequest):
    try:
        return ejecutar_copiloto(payload)
    except Exception as exc:
        raise _traducir_http(exc) from exc


@router.post(
    "/simular-entrevista/turno",
    response_model=SimularEntrevistaTurnoResponse,
    summary="Simular un turno de entrevista con un estudiante sintético",
)
def simular_turno(payload: SimularEntrevistaTurnoRequest):
    try:
        return ejecutar_turno_entrevista(payload)
    except Exception as exc:
        raise _traducir_http(exc) from exc


@router.post(
    "/simular-entrevista/evaluar",
    response_model=EvaluacionEntrevistaResponse,
    summary="Evaluar una entrevista tutorial simulada con apoyo RAG",
)
def evaluar_entrevista_endpoint(payload: EvaluarEntrevistaRequest):
    try:
        return evaluar_entrevista(payload)
    except Exception as exc:
        raise _traducir_http(exc) from exc
