import os
import shutil
from fastapi.testclient import TestClient

from backend.ai.agent import (
    BorradorConsejero,
    SalidaEvaluacionLLM,
    SalidaTurnoEstudiante,
    ejecutar_copiloto,
    ejecutar_turno_entrevista,
    evaluar_entrevista,
)
from backend.ai.config import AsistenteConfigError
from backend.ai.rag import IndiceRAG
from backend.ai.schemas import (
    AccionIntervencion,
    ConsultaAsistenteRequest,
    EvaluarEntrevistaRequest,
    PlanTutoriaEstructurado,
    SimularEntrevistaTurnoRequest,
    TrazaHerramienta,
    TurnoEntrevista,
)
from backend.main import app
from tests.test_rag import _embedder_offline


class FakeLLM:
    """Cliente LLM determinista para probar LangGraph, tools, auditoría ética y simulador."""

    def __init__(self, incluir_punitivo_primera_vez: bool = False):
        self.incluir_punitivo_primera_vez = incluir_punitivo_primera_vez
        self.llamadas_estructuradas = 0

    def generar_con_herramientas(self, system_prompt, user_prompt, tools_map, max_rounds=3):
        carga = tools_map["consultar_carga_asignaturas"]("Anatomía")
        traza = TrazaHerramienta(
            herramienta="consultar_carga_asignaturas",
            argumentos='{"asignatura": "Anatomía"}',
            resumen_resultado=f"{len(carga)} asignatura(s) consultadas",
        )
        return "Resumen cuantitativo basado en datos reales del estudiante y carga curricular.", [traza]

    def generar_estructurado(self, system_prompt, user_prompt, response_schema):
        self.llamadas_estructuradas += 1
        if response_schema is BorradorConsejero:
            texto = "Se sugiere acompañar al estudiante con cercanía y acuerdos semanales."
            if self.incluir_punitivo_primera_vez and self.llamadas_estructuradas == 1:
                texto = "Si no mejora podría enfrentar expulsión del programa."

            return BorradorConsejero(
                respuesta_texto=texto,
                plan_tutoria=PlanTutoriaEstructurado(
                    resumen_situacion="Estudiante en seguimiento formativo con oportunidad de reforzar hábitos.",
                    nivel_prioridad="medio",
                    enfoque_conversacion="Escucha activa y validación de esfuerzo.",
                    acciones_priorizadas=[
                        AccionIntervencion(
                            horizonte="esta_semana",
                            accion="Acordar sesión de monitoría entre pares de 45 minutos.",
                            responsable="conjunto",
                            justificacion="Refuerza comprensión temprana antes del segundo corte.",
                        )
                    ],
                    preguntas_apertura_entrevista=[
                        "¿Cómo te has sentido con el ritmo de la asignatura esta semana?"
                    ],
                    rutas_institucionales=["Bienestar Universitario - Acompañamiento académico"],
                    criterio_seguimiento="Revisar asistencia y avance en guía dentro de 10 días.",
                ),
            )

        if response_schema is SalidaTurnoEstudiante:
            return SalidaTurnoEstudiante(
                respuesta_estudiante="Profe, gracias por preguntar. Esta semana se me cruzaron los turnos y dormí poco.",
                estado_emocional_percibido="cansado pero receptivo",
                sugerencia_sutil_docente="Validar su esfuerzo y explorar horarios reales de descanso.",
            )

        if response_schema is SalidaEvaluacionLLM:
            return SalidaEvaluacionLLM(
                puntaje_global=4,
                resumen_evaluacion="La entrevista mantuvo un tono empático y abrió espacio de diálogo.",
                fortalezas_comunicativas=["Apertura cálida", "Validación del esfuerzo"],
                oportunidades_mejora=["Concretar una fecha exacta de seguimiento"],
                alertas_tono_punitivo=[],
                preguntas_sugeridas=["¿Qué bloque corto de la semana te resulta más viable para repasar?"],
            )

        raise AssertionError(f"Esquema inesperado: {response_schema}")

    def embed_texts(self, texts):
        return _embedder_offline(texts)


def _crear_rag_temporal(tmp_path) -> IndiceRAG:
    corpus = tmp_path / "conocimiento"
    shutil.copytree(os.path.join("backend", "data", "conocimiento"), corpus)
    return IndiceRAG(
        knowledge_dir=str(corpus),
        index_path=str(tmp_path / "idx.npz"),
        chunks_path=str(tmp_path / "chunks.json"),
        embedding_model="test-embed",
        embedder=_embedder_offline,
    )


def test_copiloto_ejecucion_completa_y_reintento_etico(tmp_path):
    rag = _crear_rag_temporal(tmp_path)
    llm_limpio = FakeLLM(incluir_punitivo_primera_vez=False)

    res = ejecutar_copiloto(
        ConsultaAsistenteRequest(
            mensaje="Prepara un plan de acompañamiento para ENF-001",
            codigo_estudiante="ENF-001",
        ),
        llm_client=llm_limpio,
        indice_rag=rag,
    )
    assert res.codigo_estudiante == "ENF-001"
    assert res.plan_tutoria is not None
    assert res.auditoria_etica_aprobada is True
    assert res.reintentos_eticos == 0
    nombres_tools = [t.herramienta for t in res.herramientas_usadas]
    assert "obtener_perfil_estudiante" in nombres_tools
    assert "consultar_carga_asignaturas" in nombres_tools
    assert "buscar_guias_acompanamiento" in nombres_tools
    assert len(res.fuentes_rag) == 3

    # Caso con palabra punitiva en primer borrador -> auditor fuerza 1 reintento y corrige
    llm_reintento = FakeLLM(incluir_punitivo_primera_vez=True)
    res_corregido = ejecutar_copiloto(
        ConsultaAsistenteRequest(mensaje="Prepara plan para ENF-002"),
        llm_client=llm_reintento,
        indice_rag=rag,
    )
    assert res_corregido.reintentos_eticos == 1
    assert res_corregido.auditoria_etica_aprobada is True
    assert "expuls" not in res_corregido.respuesta_texto.lower()


def test_simulador_entrevista_y_evaluador_detecta_tono_punitivo(tmp_path):
    rag = _crear_rag_temporal(tmp_path)
    llm = FakeLLM()

    turno = ejecutar_turno_entrevista(
        SimularEntrevistaTurnoRequest(
            codigo_estudiante="ENF-001",
            mensaje_docente="Hola, ¿cómo te has sentido esta semana con la materia?",
            historial=[],
        ),
        llm_client=llm,
    )
    assert turno.codigo_estudiante == "ENF-001"
    assert "turnos" in turno.respuesta_estudiante

    evaluacion = evaluar_entrevista(
        EvaluarEntrevistaRequest(
            codigo_estudiante="ENF-001",
            historial=[
                TurnoEntrevista(
                    rol="docente",
                    contenido="Si sigue faltando es su culpa y merece sanción.",
                ),
                TurnoEntrevista(
                    rol="estudiante",
                    contenido="Profe, estoy tratando de organizarme con el trabajo.",
                ),
            ],
        ),
        llm_client=llm,
        indice_rag=rag,
    )
    assert evaluacion.puntaje_global == 4
    assert len(evaluacion.fuentes_rag) == 3
    assert len(evaluacion.alertas_tono_punitivo) >= 1


def test_api_estado_sin_api_key_y_manejo_503(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    client = TestClient(app)

    estado_resp = client.get("/api/asistente/estado")
    assert estado_resp.status_code == 200
    body = estado_resp.json()
    assert body["configurado"] is False
    assert body["documentos_rag"] == 6
    assert body["chunks_rag"] >= 18
    assert body["orquestador"] == "langgraph"
    assert body["mcp_disponible"] is True

    consulta_resp = client.post(
        "/api/asistente/consultar",
        json={"mensaje": "Prepara un plan para ENF-001", "codigo_estudiante": "ENF-001"},
    )
    assert consulta_resp.status_code == 503


def test_api_endpoints_con_orquestacion_mockeada(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_KEY", "clave-de-prueba-no-real")
    rag = _crear_rag_temporal(tmp_path)
    llm = FakeLLM()

    import backend.ai.router as router_mod

    monkeypatch.setattr(
        router_mod,
        "ejecutar_copiloto",
        lambda payload: ejecutar_copiloto(payload, llm_client=llm, indice_rag=rag),
    )
    monkeypatch.setattr(
        router_mod,
        "ejecutar_turno_entrevista",
        lambda payload: ejecutar_turno_entrevista(payload, llm_client=llm),
    )
    monkeypatch.setattr(
        router_mod,
        "evaluar_entrevista",
        lambda payload: evaluar_entrevista(payload, llm_client=llm, indice_rag=rag),
    )

    client = TestClient(app)

    estado = client.get("/api/asistente/estado")
    assert estado.status_code == 200
    assert estado.json()["configurado"] is True

    resp_copiloto = client.post(
        "/api/asistente/consultar",
        json={"mensaje": "Prepara plan para ENF-001", "codigo_estudiante": "ENF-001"},
    )
    assert resp_copiloto.status_code == 200
    assert resp_copiloto.json()["plan_tutoria"]["nivel_prioridad"] == "medio"

    resp_404 = client.post(
        "/api/asistente/simular-entrevista/turno",
        json={"codigo_estudiante": "ENF-999", "mensaje_docente": "Hola", "historial": []},
    )
    assert resp_404.status_code == 404

    resp_turno = client.post(
        "/api/asistente/simular-entrevista/turno",
        json={"codigo_estudiante": "ENF-001", "mensaje_docente": "Hola, ¿cómo vas?", "historial": []},
    )
    assert resp_turno.status_code == 200
    assert resp_turno.json()["codigo_estudiante"] == "ENF-001"

    resp_eval = client.post(
        "/api/asistente/simular-entrevista/evaluar",
        json={
            "codigo_estudiante": "ENF-001",
            "historial": [
                {"rol": "docente", "contenido": "¿Cómo te sientes esta semana?"},
                {"rol": "estudiante", "contenido": "Un poco cansado por las prácticas."},
            ],
        },
    )
    assert resp_eval.status_code == 200
    assert resp_eval.json()["puntaje_global"] == 4


def test_mcp_server_importa_y_registra_herramientas():
    from backend.ai.mcp_server import mcp

    assert mcp.name == "alerta-enfermeria-unipamplona"
