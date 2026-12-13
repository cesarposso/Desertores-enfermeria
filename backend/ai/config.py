"""Configuración centralizada y excepciones del módulo de IA Generativa."""

import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv


PLACEHOLDER_KEY = "tu_clave_de_google_ai_studio"


class AsistenteConfigError(RuntimeError):
    """Error cuando falta o es inválida la configuración del proveedor de IA."""


class AsistenteQuotaError(RuntimeError):
    """Error cuando se supera la cuota o límite de peticiones del proveedor."""


class AsistenteProviderError(RuntimeError):
    """Error inesperado al comunicarse con el proveedor de IA."""


@dataclass(frozen=True)
class AIConfig:
    gemini_api_key: str
    chat_model: str
    embedding_model: str
    temperature: float
    knowledge_dir: str
    rag_index_path: str
    rag_chunks_path: str


def get_ai_config() -> AIConfig:
    """Carga variables de entorno desde .env (si existe) y construye AIConfig."""
    load_dotenv(override=False)

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    chat_model = os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    embedding_model = (
        os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001").strip()
        or "gemini-embedding-001"
    )
    raw_temp = os.getenv("AI_TEMPERATURE", "0.3").strip()
    try:
        temperature = float(raw_temp)
    except ValueError:
        temperature = 0.3

    return AIConfig(
        gemini_api_key=api_key,
        chat_model=chat_model,
        embedding_model=embedding_model,
        temperature=max(0.0, min(1.0, temperature)),
        knowledge_dir=os.path.join("backend", "data", "conocimiento"),
        rag_index_path=os.path.join("backend", "data", "rag_index.npz"),
        rag_chunks_path=os.path.join("backend", "data", "rag_chunks.json"),
    )


def is_ai_configured(config: Optional[AIConfig] = None) -> bool:
    """Indica si existe una clave de API válida configurada para Gemini."""
    cfg = config or get_ai_config()
    return bool(cfg.gemini_api_key) and cfg.gemini_api_key != PLACEHOLDER_KEY
