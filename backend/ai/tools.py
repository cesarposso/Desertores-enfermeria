"""Herramientas reales del dominio conectadas a SQLite, CSV, Random Forest, Mamdani y RAG."""

import json
import os
import unicodedata
from typing import Any, Dict, List, Optional
import pandas as pd

from backend.ai.rag import IndiceRAG
from backend.db import get_estudiantes_riesgo
from backend.explainability import calcular_explicabilidad_local
from backend.fuzzy_model import evaluar_estudiante_difuso
from backend.schemas import SimuladorInputRequest


DEFAULT_DB_PATH = os.path.join("backend", "data", "database.sqlite")
DEFAULT_DATASET_PATH = os.path.join("backend", "data", "dataset_sintetico.csv")
DEFAULT_CARGA_PATH = os.path.join("backend", "data", "carga_materias.json")


def _sin_tildes(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c)
    )


def obtener_perfil_estudiante(
    codigo: str,
    db_path: str = DEFAULT_DB_PATH,
    dataset_path: str = DEFAULT_DATASET_PATH,
) -> Dict[str, Any]:
    """Obtiene perfil consolidado de un estudiante cruzando SQLite, CSV (11 variables) y Mamdani."""
    codigo_norm = codigo.strip().upper()
    estudiantes = get_estudiantes_riesgo(db_path=db_path)
    registro_db = next((e for e in estudiantes if e["codigo_estudiante"] == codigo_norm), None)
    if not registro_db:
        return {"encontrado": False, "codigo_estudiante": codigo_norm}

    variables: Dict[str, Any] = {}
    if os.path.exists(dataset_path):
        df = pd.read_csv(dataset_path)
        fila = df[df["codigo_estudiante"] == codigo_norm]
        if not fila.empty:
            row = fila.iloc[0]
            variables = {
                "asignatura": str(row["asignatura"]),
                "semestre": int(row["semestre"]),
                "nota_primer_parcial": float(row["nota_primer_parcial"]),
                "promedio_acumulado_cortes": float(row["promedio_acumulado_cortes"]),
                "asistencia_pct": float(row["asistencia_pct"]),
                "repitente": int(row["repitente"]),
                "carga_percibida": float(row["carga_percibida"]),
                "horas_estudio_semana": float(row["horas_estudio_semana"]),
                "horas_sueno": float(row["horas_sueno"]),
                "apoyo_economico_familiar": int(row["apoyo_economico_familiar"]),
                "trabajo_remunerado": int(row["trabajo_remunerado"]),
                "intencion_seguir": int(row["intencion_seguir"]),
            }

    evaluacion_difusa = evaluar_estudiante_difuso(variables) if variables else None

    return {
        "encontrado": True,
        "codigo_estudiante": registro_db["codigo_estudiante"],
        "asignatura": registro_db["asignatura"],
        "semestre": registro_db["semestre"],
        "probabilidad_riesgo": registro_db["probabilidad_riesgo"],
        "nivel_riesgo": registro_db["nivel_riesgo"],
        "factor_principal": registro_db["factor_principal"],
        "factores_detalle": registro_db["factores_detalle"],
        "estado_tutoria": registro_db["estado_tutoria"],
        "fecha_tutoria": registro_db.get("fecha_tutoria"),
        "variables": variables,
        "evaluacion_difusa": evaluacion_difusa,
    }


def simular_escenario_estudiante(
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
    """Ejecuta una simulación what-if con Random Forest, Tree Path y Lógica Difusa Mamdani."""
    payload = SimuladorInputRequest(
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

    from backend.main import get_modelo_bundle

    bundle = get_modelo_bundle()
    model = bundle["model"]
    feature_names = bundle["feature_names"]
    base_prob = bundle.get("base_prob", 0.5)

    data_dict = payload.model_dump()
    row_df = pd.DataFrame([data_dict])
    X = row_df[feature_names]

    prob_riesgo = round(float(model.predict_proba(X)[0, 1] * 100), 1)
    if prob_riesgo >= 60.0:
        nivel = "alto"
    elif prob_riesgo >= 35.0:
        nivel = "medio"
    else:
        nivel = "bajo"

    factores = calcular_explicabilidad_local(model, row_df, feature_names, base_prob)
    res_difuso = evaluar_estudiante_difuso(data_dict)

    return {
        "probabilidad_riesgo": prob_riesgo,
        "nivel_riesgo": nivel,
        "factores_criticos": factores,
        "evaluacion_difusa": res_difuso,
    }


def consultar_carga_asignaturas(
    asignatura: Optional[str] = None,
    carga_path: str = DEFAULT_CARGA_PATH,
) -> List[Dict[str, Any]]:
    """Consulta la carga percibida y tasa de alerta de las asignaturas de Enfermería."""
    if not os.path.exists(carga_path):
        return []

    with open(carga_path, "r", encoding="utf-8") as fh:
        datos: List[Dict[str, Any]] = json.load(fh)

    if not asignatura:
        return datos

    filtro = _sin_tildes(asignatura.strip())
    return [m for m in datos if filtro in _sin_tildes(m.get("asignatura", ""))]


def buscar_guias_acompanamiento(
    consulta: str,
    top_k: int = 3,
    indice_rag: Optional[IndiceRAG] = None,
) -> List[Dict[str, Any]]:
    """Consulta la base documental RAG de protocolos pedagógicos en Enfermería."""
    rag = indice_rag or IndiceRAG()
    fuentes = rag.buscar(consulta=consulta, top_k=top_k)
    return [f.model_dump() for f in fuentes]
