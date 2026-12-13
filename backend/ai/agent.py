"""Orquestación LangGraph / Multiagente para Copiloto de Tutoría (A) y Simulador de Entrevista (C)."""

import json
import re
from typing import Any, Dict, List, Optional, TypedDict
from langgraph.graph import END, StateGraph
from pydantic import BaseModel, Field

from backend.ai.llm import ClienteGemini, ClienteLLMProtocol
from backend.ai.prompts import (
    PROMPT_CORRECCION_ETICA,
    SYSTEM_PROMPT_ANALISTA,
    SYSTEM_PROMPT_CONSEJERO,
    SYSTEM_PROMPT_EVALUADOR_ENTREVISTA,
    construir_prompt_estudiante_sintetico,
    detectar_terminos_punitivos,
)
from backend.ai.rag import IndiceRAG
from backend.ai.schemas import (
    ConsultaAsistenteRequest,
    EvaluacionEntrevistaResponse,
    EvaluarEntrevistaRequest,
    FuenteRAG,
    PlanTutoriaEstructurado,
    RespuestaAsistenteResponse,
    SimularEntrevistaTurnoRequest,
    SimularEntrevistaTurnoResponse,
    TrazaHerramienta,
)
from backend.ai.tools import (
    buscar_guias_acompanamiento,
    consultar_carga_asignaturas,
    obtener_perfil_estudiante,
    simular_escenario_estudiante,
)


CODIGO_RE = re.compile(r"\bENF-\d{3}\b", re.IGNORECASE)


class BorradorConsejero(BaseModel):
    respuesta_texto: str = Field(..., min_length=10, max_length=3500)
    plan_tutoria: Optional[PlanTutoriaEstructurado] = None


class SalidaTurnoEstudiante(BaseModel):
    respuesta_estudiante: str = Field(..., min_length=1, max_length=1500)
    estado_emocional_percibido: str = Field(..., min_length=2, max_length=120)
    sugerencia_sutil_docente: Optional[str] = Field(default=None, max_length=300)


class SalidaEvaluacionLLM(BaseModel):
    puntaje_global: int = Field(..., ge=1, le=5)
    resumen_evaluacion: str = Field(..., min_length=10, max_length=900)
    fortalezas_comunicativas: List[str] = Field(default_factory=list, max_length=6)
    oportunidades_mejora: List[str] = Field(default_factory=list, max_length=6)
    alertas_tono_punitivo: List[str] = Field(default_factory=list, max_length=6)
    preguntas_sugeridas: List[str] = Field(default_factory=list, max_length=5)


class EstadoCopiloto(TypedDict):
    mensaje: str
    codigo_estudiante: Optional[str]
    historial_texto: str
    perfil_precargado: Optional[Dict[str, Any]]
    resumen_analista: str
    herramientas_usadas: List[Dict[str, Any]]
    fuentes_rag: List[Dict[str, Any]]
    respuesta_texto: str
    plan_tutoria: Optional[Dict[str, Any]]
    hallazgos_eticos: List[str]
    reintentos_eticos: int
    auditoria_etica_aprobada: bool


def _extraer_codigo_estudiante(req: ConsultaAsistenteRequest) -> Optional[str]:
    if req.codigo_estudiante:
        return req.codigo_estudiante.strip().upper()
    match = CODIGO_RE.search(req.mensaje)
    return match.group(0).upper() if match else None


def _texto_plan_para_auditoria(respuesta_texto: str, plan_dict: Optional[Dict[str, Any]]) -> str:
    partes = [respuesta_texto]
    if plan_dict:
        partes.extend(
            [
                str(plan_dict.get("resumen_situacion", "")),
                str(plan_dict.get("enfoque_conversacion", "")),
                str(plan_dict.get("criterio_seguimiento", "")),
            ]
        )
        for acc in plan_dict.get("acciones_priorizadas", []):
            partes.append(str(acc.get("accion", "")))
            partes.append(str(acc.get("justificacion", "")))
        for preg in plan_dict.get("preguntas_apertura_entrevista", []):
            partes.append(str(preg))
        for ruta in plan_dict.get("rutas_institucionales", []):
            partes.append(str(ruta))
    return "\n".join(partes)


def construir_grafo_copiloto(
    llm: ClienteLLMProtocol,
    indice_rag: IndiceRAG,
):
    """Construye el grafo LangGraph: Analista -> Consejero -> Auditor Ético (máx 1 reintento)."""

    def nodo_analista(state: EstadoCopiloto) -> Dict[str, Any]:
        codigo = state.get("codigo_estudiante")
        trazas: List[TrazaHerramienta] = []
        perfil: Optional[Dict[str, Any]] = None

        if codigo:
            perfil = obtener_perfil_estudiante(codigo)
            trazas.append(
                TrazaHerramienta(
                    herramienta="obtener_perfil_estudiante",
                    argumentos=json.dumps({"codigo": codigo}, ensure_ascii=False),
                    resumen_resultado=(
                        f"encontrado=True, riesgo={perfil.get('probabilidad_riesgo')}%, nivel={perfil.get('nivel_riesgo')}"
                        if perfil.get("encontrado")
                        else f"encontrado=False para {codigo}"
                    ),
                )
            )

        contexto_perfil = (
            f"\nPerfil precargado del estudiante {codigo}:\n{json.dumps(perfil, ensure_ascii=False)}\n"
            if perfil
            else ""
        )
        user_prompt = (
            f"Consulta del docente: {state['mensaje']}\n"
            f"Historial reciente:\n{state['historial_texto'] or 'Sin mensajes previos.'}\n"
            f"{contexto_perfil}\n"
            "Usa las herramientas necesarias (por ejemplo simular_escenario_estudiante para what-if "
            "o consultar_carga_asignaturas para contexto curricular) y entrega un análisis cuantitativo objetivo."
        )

        tools_map = {
            "obtener_perfil_estudiante": obtener_perfil_estudiante,
            "simular_escenario_estudiante": simular_escenario_estudiante,
            "consultar_carga_asignaturas": consultar_carga_asignaturas,
        }
        resumen_analista, trazas_llm = llm.generar_con_herramientas(
            system_prompt=SYSTEM_PROMPT_ANALISTA,
            user_prompt=user_prompt,
            tools_map=tools_map,
            max_rounds=3,
        )
        todas_trazas = [t.model_dump() for t in (trazas + trazas_llm)]
        return {
            "perfil_precargado": perfil,
            "resumen_analista": resumen_analista,
            "herramientas_usadas": todas_trazas,
        }

    def nodo_consejero(state: EstadoCopiloto) -> Dict[str, Any]:
        fuentes = state.get("fuentes_rag") or []
        trazas = list(state.get("herramientas_usadas") or [])

        if not fuentes:
            perfil = state.get("perfil_precargado") or {}
            factor = perfil.get("factor_principal", "") if perfil.get("encontrado") else ""
            asig = perfil.get("asignatura", "") if perfil.get("encontrado") else ""
            consulta_rag = f"{state['mensaje']} {asig} {factor}".strip()
            fuentes = buscar_guias_acompanamiento(consulta_rag, top_k=3, indice_rag=indice_rag)
            trazas.append(
                TrazaHerramienta(
                    herramienta="buscar_guias_acompanamiento",
                    argumentos=json.dumps({"consulta": consulta_rag[:100], "top_k": 3}, ensure_ascii=False),
                    resumen_resultado=f"{len(fuentes)} fragmentos recuperados",
                ).model_dump()
            )

        correccion = ""
        if state.get("hallazgos_eticos"):
            correccion = "\n\n" + PROMPT_CORRECCION_ETICA.format(
                terminos=", ".join(state["hallazgos_eticos"])
            )

        user_prompt = (
            f"Solicitud del docente: {state['mensaje']}\n"
            f"Código estudiante: {state.get('codigo_estudiante') or 'Consulta general'}\n"
            f"Análisis cuantitativo del Analista:\n{state.get('resumen_analista', '')}\n\n"
            f"Guías pedagógicas recuperadas (RAG):\n{json.dumps(fuentes, ensure_ascii=False)}"
            f"{correccion}"
        )

        borrador = llm.generar_estructurado(
            system_prompt=SYSTEM_PROMPT_CONSEJERO,
            user_prompt=user_prompt,
            response_schema=BorradorConsejero,
        )
        return {
            "fuentes_rag": fuentes,
            "herramientas_usadas": trazas,
            "respuesta_texto": borrador.respuesta_texto,
            "plan_tutoria": borrador.plan_tutoria.model_dump() if borrador.plan_tutoria else None,
        }

    def nodo_auditor(state: EstadoCopiloto) -> Dict[str, Any]:
        texto_total = _texto_plan_para_auditoria(
            state.get("respuesta_texto", ""),
            state.get("plan_tutoria"),
        )
        hallazgos = detectar_terminos_punitivos(texto_total)
        reintentos = int(state.get("reintentos_eticos", 0))

        if hallazgos and reintentos < 1:
            return {
                "hallazgos_eticos": hallazgos,
                "reintentos_eticos": reintentos + 1,
                "auditoria_etica_aprobada": False,
            }

        return {
            "hallazgos_eticos": hallazgos,
            "reintentos_eticos": reintentos,
            "auditoria_etica_aprobada": len(hallazgos) == 0,
        }

    def ruta_post_auditoria(state: EstadoCopiloto) -> str:
        if state.get("hallazgos_eticos") and not state.get("auditoria_etica_aprobada"):
            if int(state.get("reintentos_eticos", 0)) <= 1:
                return "reintentar"
        return "finalizar"

    grafo = StateGraph(EstadoCopiloto)
    grafo.add_node("analista_riesgo", nodo_analista)
    grafo.add_node("consejero_pedagogico", nodo_consejero)
    grafo.add_node("auditor_etico", nodo_auditor)

    grafo.set_entry_point("analista_riesgo")
    grafo.add_edge("analista_riesgo", "consejero_pedagogico")
    grafo.add_edge("consejero_pedagogico", "auditor_etico")
    grafo.add_conditional_edges(
        "auditor_etico",
        ruta_post_auditoria,
        {
            "reintentar": "consejero_pedagogico",
            "finalizar": END,
        },
    )
    return grafo.compile()


def ejecutar_copiloto(
    req: ConsultaAsistenteRequest,
    llm_client: Optional[ClienteLLMProtocol] = None,
    indice_rag: Optional[IndiceRAG] = None,
) -> RespuestaAsistenteResponse:
    """Ejecuta el grafo LangGraph del Copiloto de Tutoría Preventiva."""
    llm = llm_client or ClienteGemini()
    rag = indice_rag or IndiceRAG(embedder=llm.embed_texts)

    codigo = _extraer_codigo_estudiante(req)
    historial_texto = "\n".join(
        f"- {m.rol}: {m.contenido}" for m in req.historial[-6:]
    )

    app_grafo = construir_grafo_copiloto(llm=llm, indice_rag=rag)
    estado_final = app_grafo.invoke(
        {
            "mensaje": req.mensaje,
            "codigo_estudiante": codigo,
            "historial_texto": historial_texto,
            "perfil_precargado": None,
            "resumen_analista": "",
            "herramientas_usadas": [],
            "fuentes_rag": [],
            "respuesta_texto": "",
            "plan_tutoria": None,
            "hallazgos_eticos": [],
            "reintentos_eticos": 0,
            "auditoria_etica_aprobada": True,
        }
    )

    plan_raw = estado_final.get("plan_tutoria")
    plan_obj = PlanTutoriaEstructurado(**plan_raw) if plan_raw else None

    return RespuestaAsistenteResponse(
        respuesta_texto=estado_final["respuesta_texto"],
        plan_tutoria=plan_obj,
        codigo_estudiante=codigo,
        herramientas_usadas=[TrazaHerramienta(**t) for t in estado_final.get("herramientas_usadas", [])],
        fuentes_rag=[FuenteRAG(**f) for f in estado_final.get("fuentes_rag", [])],
        auditoria_etica_aprobada=bool(estado_final.get("auditoria_etica_aprobada", True)),
        reintentos_eticos=int(estado_final.get("reintentos_eticos", 0)),
    )


def ejecutar_turno_entrevista(
    req: SimularEntrevistaTurnoRequest,
    llm_client: Optional[ClienteLLMProtocol] = None,
) -> SimularEntrevistaTurnoResponse:
    """Genera el turno de respuesta del estudiante sintético coherente con sus 11 variables."""
    perfil = obtener_perfil_estudiante(req.codigo_estudiante)
    if not perfil.get("encontrado"):
        raise LookupError(f"Estudiante con código '{req.codigo_estudiante}' no encontrado.")

    llm = llm_client or ClienteGemini()
    system_prompt = construir_prompt_estudiante_sintetico(perfil)
    historial_txt = "\n".join(
        f"{'Docente' if t.rol == 'docente' else 'Estudiante'}: {t.contenido}"
        for t in req.historial[-16:]
    )
    user_prompt = (
        f"Historial de la entrevista:\n{historial_txt or 'Inicio de la tutoría.'}\n\n"
        f"Mensaje actual del docente:\nDocente: {req.mensaje_docente}\n\n"
        "Responde como el estudiante sintético."
    )

    salida = llm.generar_estructurado(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_schema=SalidaTurnoEstudiante,
    )
    return SimularEntrevistaTurnoResponse(
        codigo_estudiante=perfil["codigo_estudiante"],
        respuesta_estudiante=salida.respuesta_estudiante,
        estado_emocional_percibido=salida.estado_emocional_percibido,
        sugerencia_sutil_docente=salida.sugerencia_sutil_docente,
    )


def evaluar_entrevista(
    req: EvaluarEntrevistaRequest,
    llm_client: Optional[ClienteLLMProtocol] = None,
    indice_rag: Optional[IndiceRAG] = None,
) -> EvaluacionEntrevistaResponse:
    """Evalúa la entrevista tutorial completada apoyándose en las variables del caso y el RAG."""
    perfil = obtener_perfil_estudiante(req.codigo_estudiante)
    if not perfil.get("encontrado"):
        raise LookupError(f"Estudiante con código '{req.codigo_estudiante}' no encontrado.")

    llm = llm_client or ClienteGemini()
    rag = indice_rag or IndiceRAG(embedder=llm.embed_texts)

    consulta_rag = (
        f"entrevista tutorial no punitiva preguntas abiertas {perfil.get('asignatura', '')} "
        f"{perfil.get('factor_principal', '')}"
    ).strip()
    fuentes_raw = buscar_guias_acompanamiento(consulta_rag, top_k=3, indice_rag=rag)

    conversacion = "\n".join(
        f"- {t.rol}: {t.contenido}" for t in req.historial
    )
    user_prompt = (
        f"Perfil del estudiante ({perfil['codigo_estudiante']}):\n"
        f"{json.dumps({k: perfil[k] for k in ('asignatura', 'semestre', 'nivel_riesgo', 'probabilidad_riesgo', 'factor_principal', 'variables')}, ensure_ascii=False)}\n\n"
        f"Guías pedagógicas RAG relevantes:\n{json.dumps(fuentes_raw, ensure_ascii=False)}\n\n"
        f"Transcripción de la entrevista:\n{conversacion}"
    )

    evaluacion_llm = llm.generar_estructurado(
        system_prompt=SYSTEM_PROMPT_EVALUADOR_ENTREVISTA,
        user_prompt=user_prompt,
        response_schema=SalidaEvaluacionLLM,
    )

    # Complementar con detección determinista de términos punitivos en los mensajes del docente
    alertas = list(evaluacion_llm.alertas_tono_punitivo)
    for turno in req.historial:
        if turno.rol == "docente":
            hallados = detectar_terminos_punitivos(turno.contenido)
            if hallados:
                aviso = f"Se detectó lenguaje potencialmente punitivo ({', '.join(hallados)}) en: \"{turno.contenido[:80]}\""
                if aviso not in alertas:
                    alertas.append(aviso)

    return EvaluacionEntrevistaResponse(
        codigo_estudiante=perfil["codigo_estudiante"],
        puntaje_global=evaluacion_llm.puntaje_global,
        resumen_evaluacion=evaluacion_llm.resumen_evaluacion,
        fortalezas_comunicativas=evaluacion_llm.fortalezas_comunicativas,
        oportunidades_mejora=evaluacion_llm.oportunidades_mejora,
        alertas_tono_punitivo=alertas[:6],
        preguntas_sugeridas=evaluacion_llm.preguntas_sugeridas,
        fuentes_rag=[FuenteRAG(**f) for f in fuentes_raw],
    )
