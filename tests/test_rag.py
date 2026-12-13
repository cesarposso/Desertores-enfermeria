import os
import shutil
import numpy as np

from backend.ai.prompts import detectar_terminos_punitivos
from backend.ai.rag import (
    IndiceRAG,
    cargar_y_trocear_documentos,
    contar_documentos_y_chunks,
)


VOCABULARIO_TEST = [
    "entrevista",
    "empatica",
    "parcial",
    "repitente",
    "asistencia",
    "trabajo",
    "sueno",
    "sobrecarga",
    "bienestar",
    "vocacion",
    "farmacologia",
    "bioquimica",
]


def _embedder_offline(textos):
    vectores = []
    for t in textos:
        lower = t.lower()
        vec = [float(lower.count(palabra)) for palabra in VOCABULARIO_TEST]
        if sum(vec) == 0.0:
            vec[0] = 0.1
        vectores.append(vec)
    return np.asarray(vectores, dtype=np.float32)


def test_conocimiento_real_cantidad_y_tono_no_punitivo():
    knowledge_dir = os.path.join("backend", "data", "conocimiento")
    n_docs, n_chunks = contar_documentos_y_chunks(knowledge_dir)
    assert n_docs == 6
    assert n_chunks >= 18

    chunks, hash_val = cargar_y_trocear_documentos(knowledge_dir)
    assert len(chunks) == n_chunks
    assert len(hash_val) == 64

    for chunk in chunks:
        hallazgos = detectar_terminos_punitivos(chunk["texto"])
        assert hallazgos == [], f"Término punitivo {hallazgos} en {chunk['id_documento']} / {chunk['seccion']}"


def test_indice_rag_cache_y_busqueda_determinista(tmp_path):
    corpus_dir = tmp_path / "conocimiento"
    shutil.copytree(os.path.join("backend", "data", "conocimiento"), corpus_dir)

    llamadas = {"count": 0}

    def embedder_contado(textos):
        llamadas["count"] += 1
        return _embedder_offline(textos)

    index_path = str(tmp_path / "rag_index.npz")
    chunks_path = str(tmp_path / "rag_chunks.json")

    rag = IndiceRAG(
        knowledge_dir=str(corpus_dir),
        index_path=index_path,
        chunks_path=chunks_path,
        embedding_model="test-embed",
        embedder=embedder_contado,
    )

    resultados = rag.buscar("fatiga sobrecarga y pocas horas de sueno", top_k=3)
    assert len(resultados) == 3
    assert os.path.exists(index_path)
    assert os.path.exists(chunks_path)
    # 1 llamada para indexar corpus + 1 para consulta
    assert llamadas["count"] == 2
    assert any("04_protocolo_sobrecarga_fatiga_y_sueno.md" == r.id_documento for r in resultados)

    # Nueva instancia reutiliza caché en disco sin re-indexar corpus
    rag_recargado = IndiceRAG(
        knowledge_dir=str(corpus_dir),
        index_path=index_path,
        chunks_path=chunks_path,
        embedding_model="test-embed",
        embedder=embedder_contado,
    )
    resultados_2 = rag_recargado.buscar("farmacologia dosis", top_k=2)
    assert len(resultados_2) == 2
    # Solo 1 llamada adicional (la de la consulta)
    assert llamadas["count"] == 3

    # Si cambia un documento, se invalida la caché y re-indexa
    doc_extra = corpus_dir / "07_extra.md"
    doc_extra.write_text("# Documento Extra\n\n## Prueba\nTexto nuevo de bienestar.", encoding="utf-8")
    rag_recargado.buscar("bienestar", top_k=1)
    assert llamadas["count"] == 5
