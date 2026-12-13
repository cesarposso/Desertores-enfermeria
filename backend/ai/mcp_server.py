"""Servidor MCP ligero (mcp 2.x) que expone las 4 herramientas del dominio."""

from typing import Any, Dict, List, Optional
from mcp.server.mcpserver import MCPServer

from backend.ai.tools import (
    buscar_guias_acompanamiento,
    consultar_carga_asignaturas,
    obtener_perfil_estudiante,
    simular_escenario_estudiante,
)

mcp = MCPServer("alerta-enfermeria-unipamplona")


@mcp.tool()
def tool_obtener_perfil_estudiante(codigo: str) -> Dict[str, Any]:
    """Obtiene perfil SQLite, 11 variables socioacadémicas y evaluación difusa de ENF-XXX."""
    return obtener_perfil_estudiante(codigo=codigo)


@mcp.tool()
def tool_simular_escenario_estudiante(
    asignatura: str,
    nota_primer_parcial: float,
    promedio_acumulado_cortes: float,
    asistencia_pct: float,
    repitente: int,
    semestre: int,
    carga_percibida: float,
    horas_estudio_semana: float,
    horas_sueno: float,
    apoyo_economico_familiar: int,
    trabajo_remunerado: int,
    intencion_seguir: int,
) -> Dict[str, Any]:
    """Simula escenarios what-if usando Random Forest, Tree Path y Lógica Difusa Mamdani."""
    return simular_escenario_estudiante(
        asignatura=asignatura,
        nota_primer_parcial=nota_primer_parcial,
        promedio_acumulado_cortes=promedio_acumulado_cortes,
        asistencia_pct=asistencia_pct,
        repitente=repitente,
        semestre=semestre,
        carga_percibida=carga_percibida,
        horas_estudio_semana=horas_estudio_semana,
        horas_sueno=horas_sueno,
        apoyo_economico_familiar=apoyo_economico_familiar,
        trabajo_remunerado=trabajo_remunerado,
        intencion_seguir=intencion_seguir,
    )


@mcp.tool()
def tool_consultar_carga_asignaturas(asignatura: Optional[str] = None) -> List[Dict[str, Any]]:
    """Consulta la carga percibida promedio y tasa de alerta de las asignaturas de Enfermería."""
    return consultar_carga_asignaturas(asignatura=asignatura)


@mcp.tool()
def tool_buscar_guias_acompanamiento(consulta: str, top_k: int = 3) -> List[Dict[str, Any]]:
    """Busca protocolos pedagógicos y rutas institucionales relevantes mediante RAG."""
    return buscar_guias_acompanamiento(consulta=consulta, top_k=top_k)


if __name__ == "__main__":
    mcp.run()
