import os
import shutil

from backend.ai.rag import IndiceRAG
from backend.ai.tools import (
    buscar_guias_acompanamiento,
    consultar_carga_asignaturas,
    obtener_perfil_estudiante,
    simular_escenario_estudiante,
)
from tests.test_rag import _embedder_offline


def test_obtener_perfil_estudiante_existente_e_inexistente():
    perfil = obtener_perfil_estudiante("ENF-001")
    assert perfil["encontrado"] is True
    assert perfil["codigo_estudiante"] == "ENF-001"
    assert "variables" in perfil
    assert len(perfil["variables"]) == 12  # 11 variables + asignatura
    assert "asistencia_pct" in perfil["variables"]
    assert perfil["evaluacion_difusa"] is not None
    assert 0.0 <= perfil["evaluacion_difusa"]["probabilidad_difusa"] <= 100.0

    inexistente = obtener_perfil_estudiante("ENF-999")
    assert inexistente == {"encontrado": False, "codigo_estudiante": "ENF-999"}


def test_simular_escenario_what_if():
    alto = simular_escenario_estudiante(
        asignatura="Farmacología Clínica",
        nota_primer_parcial=2.0,
        promedio_acumulado_cortes=2.2,
        asistencia_pct=55.0,
        repitente=1,
        semestre=4,
        carga_percibida=4.7,
        horas_estudio_semana=4.0,
        horas_sueno=4.8,
        apoyo_economico_familiar=0,
        trabajo_remunerado=1,
        intencion_seguir=0,
    )
    mejorado = simular_escenario_estudiante(
        asignatura="Farmacología Clínica",
        nota_primer_parcial=3.6,
        promedio_acumulado_cortes=3.8,
        asistencia_pct=90.0,
        repitente=0,
        semestre=4,
        carga_percibida=3.0,
        horas_estudio_semana=16.0,
        horas_sueno=7.5,
        apoyo_economico_familiar=1,
        trabajo_remunerado=0,
        intencion_seguir=1,
    )
    assert alto["nivel_riesgo"] == "alto"
    assert mejorado["nivel_riesgo"] == "bajo"
    assert alto["probabilidad_riesgo"] > mejorado["probabilidad_riesgo"]
    assert len(alto["factores_criticos"]) >= 3


def test_consultar_carga_asignaturas():
    todas = consultar_carga_asignaturas()
    assert len(todas) == 6

    filtrada = consultar_carga_asignaturas("farmacologia")
    assert len(filtrada) == 1
    assert filtrada[0]["asignatura"] == "Farmacología Clínica"


def test_buscar_guias_acompanamiento_offline(tmp_path):
    corpus_dir = tmp_path / "conocimiento"
    shutil.copytree(os.path.join("backend", "data", "conocimiento"), corpus_dir)
    rag = IndiceRAG(
        knowledge_dir=str(corpus_dir),
        index_path=str(tmp_path / "idx.npz"),
        chunks_path=str(tmp_path / "chunks.json"),
        embedding_model="test-embed",
        embedder=_embedder_offline,
    )
    fuentes = buscar_guias_acompanamiento("asistencia y trabajo simultaneo", top_k=2, indice_rag=rag)
    assert len(fuentes) == 2
    assert "titulo" in fuentes[0]
    assert "seccion" in fuentes[0]
