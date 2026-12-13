"""Motor RAG ligero con chunking por secciones, embeddings Gemini y caché NumPy (.npz + JSON)."""

import hashlib
import json
import os
from typing import Callable, Dict, List, Optional, Tuple
import numpy as np

from backend.ai.config import AsistenteConfigError, get_ai_config, is_ai_configured
from backend.ai.schemas import FuenteRAG


EmbedderFn = Callable[[List[str]], np.ndarray]


def _normalizar_filas(matriz: np.ndarray) -> np.ndarray:
    """Normaliza filas L2 evitando divisiones por cero."""
    if matriz.size == 0:
        return matriz
    normas = np.linalg.norm(matriz, axis=1, keepdims=True)
    normas = np.where(normas == 0.0, 1.0, normas)
    return matriz / normas


def cargar_y_trocear_documentos(knowledge_dir: str) -> Tuple[List[Dict[str, str]], str]:
    """Lee archivos .md de knowledge_dir, los divide por secciones '##' y calcula hash SHA-256."""
    if not os.path.isdir(knowledge_dir):
        return [], ""

    archivos = sorted(f for f in os.listdir(knowledge_dir) if f.endswith(".md"))
    if not archivos:
        return [], ""

    hasher = hashlib.sha256()
    chunks: List[Dict[str, str]] = []

    for nombre in archivos:
        ruta = os.path.join(knowledge_dir, nombre)
        with open(ruta, "r", encoding="utf-8") as fh:
            contenido = fh.read()
        hasher.update(nombre.encode("utf-8"))
        hasher.update(contenido.encode("utf-8"))

        lineas = contenido.splitlines()
        titulo = nombre.replace(".md", "").replace("_", " ").title()
        for linea in lineas:
            if linea.startswith("# "):
                titulo = linea[2:].strip()
                break

        seccion_actual = "Introducción"
        buffer: List[str] = []

        def _volcar_chunk():
            texto = "\n".join(buffer).strip()
            if texto:
                chunks.append(
                    {
                        "id_documento": nombre,
                        "titulo": titulo,
                        "seccion": seccion_actual,
                        "texto": f"{titulo} — {seccion_actual}\n{texto}",
                        "fragmento": texto,
                    }
                )

        for linea in lineas:
            if linea.startswith("# "):
                continue
            if linea.startswith("## "):
                _volcar_chunk()
                seccion_actual = linea[3:].strip()
                buffer = []
            else:
                buffer.append(linea)
        _volcar_chunk()

    return chunks, hasher.hexdigest()


def contar_documentos_y_chunks(knowledge_dir: str) -> Tuple[int, int]:
    """Cuenta archivos .md y chunks sin invocar embeddings ni requerir API key."""
    if not os.path.isdir(knowledge_dir):
        return 0, 0
    archivos = [f for f in os.listdir(knowledge_dir) if f.endswith(".md")]
    chunks, _ = cargar_y_trocear_documentos(knowledge_dir)
    return len(archivos), len(chunks)


def _gemini_embedder_por_defecto(textos: List[str], model_name: str, api_key: str) -> np.ndarray:
    """Genera embeddings usando google-genai."""
    from google import genai

    client = genai.Client(api_key=api_key)
    response = client.models.embed_content(model=model_name, contents=textos)
    vectores = [item.values for item in response.embeddings]
    return np.asarray(vectores, dtype=np.float32)


class IndiceRAG:
    """Índice vectorial en memoria respaldado por caché .npz + .json en disco."""

    def __init__(
        self,
        knowledge_dir: Optional[str] = None,
        index_path: Optional[str] = None,
        chunks_path: Optional[str] = None,
        embedding_model: Optional[str] = None,
        embedder: Optional[EmbedderFn] = None,
    ):
        cfg = get_ai_config()
        self.knowledge_dir = knowledge_dir or cfg.knowledge_dir
        self.index_path = index_path or cfg.rag_index_path
        self.chunks_path = chunks_path or cfg.rag_chunks_path
        self.embedding_model = embedding_model or cfg.embedding_model
        self._embedder_custom = embedder

        self._chunks: List[Dict[str, str]] = []
        self._embeddings_norm: Optional[np.ndarray] = None
        self._hash_corpus: str = ""

    def _embed(self, textos: List[str]) -> np.ndarray:
        if self._embedder_custom is not None:
            return np.asarray(self._embedder_custom(textos), dtype=np.float32)

        cfg = get_ai_config()
        if not is_ai_configured(cfg):
            raise AsistenteConfigError(
                "Falta configurar GEMINI_API_KEY en el archivo .env para generar embeddings del RAG."
            )
        return _gemini_embedder_por_defecto(textos, self.embedding_model, cfg.gemini_api_key)

    def asegurar_indice(self) -> None:
        """Carga caché válida o reconstruye embeddings si los documentos o el modelo cambiaron."""
        chunks_actuales, hash_actual = cargar_y_trocear_documentos(self.knowledge_dir)
        if not chunks_actuales:
            self._chunks = []
            self._embeddings_norm = np.zeros((0, 1), dtype=np.float32)
            self._hash_corpus = ""
            return

        if (
            self._embeddings_norm is not None
            and self._hash_corpus == hash_actual
            and len(self._chunks) == len(chunks_actuales)
        ):
            return

        # Intentar leer caché persistida en disco
        if os.path.exists(self.index_path) and os.path.exists(self.chunks_path):
            try:
                with open(self.chunks_path, "r", encoding="utf-8") as fh:
                    meta = json.load(fh)
                if (
                    meta.get("hash_corpus") == hash_actual
                    and meta.get("embedding_model") == self.embedding_model
                    and len(meta.get("chunks", [])) == len(chunks_actuales)
                ):
                    with np.load(self.index_path) as data:
                        matriz = data["embeddings"].astype(np.float32)
                    if matriz.shape[0] == len(chunks_actuales):
                        self._chunks = meta["chunks"]
                        self._embeddings_norm = _normalizar_filas(matriz)
                        self._hash_corpus = hash_actual
                        return
            except Exception:
                # Si la caché está corrupta o incompleta, se regenera abajo
                pass

        # Generar nuevos embeddings y persistir caché
        textos = [c["texto"] for c in chunks_actuales]
        matriz = self._embed(textos)
        os.makedirs(os.path.dirname(os.path.abspath(self.index_path)), exist_ok=True)
        np.savez_compressed(self.index_path, embeddings=matriz)
        with open(self.chunks_path, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "hash_corpus": hash_actual,
                    "embedding_model": self.embedding_model,
                    "chunks": chunks_actuales,
                },
                fh,
                ensure_ascii=False,
                indent=2,
            )

        self._chunks = chunks_actuales
        self._embeddings_norm = _normalizar_filas(matriz)
        self._hash_corpus = hash_actual

    def buscar(self, consulta: str, top_k: int = 3) -> List[FuenteRAG]:
        """Recupera los fragmentos más relevantes por similitud coseno."""
        if not consulta.strip() or top_k <= 0:
            return []

        self.asegurar_indice()
        if not self._chunks or self._embeddings_norm is None or len(self._chunks) == 0:
            return []

        vec_consulta = self._embed([consulta])
        if vec_consulta.ndim == 1:
            vec_consulta = vec_consulta.reshape(1, -1)
        vec_consulta_norm = _normalizar_filas(vec_consulta)[0]

        scores = self._embeddings_norm @ vec_consulta_norm
        k = min(top_k, len(self._chunks))
        top_indices = np.argsort(scores)[::-1][:k]

        resultados: List[FuenteRAG] = []
        for idx in top_indices:
            chunk = self._chunks[int(idx)]
            sim = float(np.clip(scores[int(idx)], -1.0, 1.0))
            resultados.append(
                FuenteRAG(
                    id_documento=chunk["id_documento"],
                    titulo=chunk["titulo"],
                    seccion=chunk["seccion"],
                    fragmento=chunk["fragmento"],
                    similitud=round(sim, 4),
                )
            )
        return resultados
