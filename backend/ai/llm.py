"""Adaptador delgado sobre google-genai para tool calling, salidas estructuradas y embeddings."""

import json
from typing import Any, Callable, Dict, List, Optional, Protocol, Tuple, Type, TypeVar
import numpy as np
from pydantic import BaseModel

from backend.ai.config import (
    AIConfig,
    AsistenteConfigError,
    AsistenteProviderError,
    AsistenteQuotaError,
    get_ai_config,
    is_ai_configured,
)
from backend.ai.schemas import TrazaHerramienta

T = TypeVar("T", bound=BaseModel)


class ClienteLLMProtocol(Protocol):
    """Interfaz mínima para desacoplar la orquestación del proveedor LLM en pruebas."""

    def generar_con_herramientas(
        self,
        system_prompt: str,
        user_prompt: str,
        tools_map: Dict[str, Callable[..., Any]],
        max_rounds: int = 3,
    ) -> Tuple[str, List[TrazaHerramienta]]: ...

    def generar_estructurado(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: Type[T],
    ) -> T: ...

    def embed_texts(self, texts: List[str]) -> np.ndarray: ...


def _resumir_resultado(resultado: Any) -> str:
    texto = json.dumps(resultado, ensure_ascii=False, default=str)
    return texto if len(texto) <= 220 else f"{texto[:217]}..."


class ClienteGemini:
    """Cliente oficial de Google Gemini usando google-genai."""

    def __init__(self, config: Optional[AIConfig] = None):
        self.config = config or get_ai_config()

    def _get_client(self):
        if not is_ai_configured(self.config):
            raise AsistenteConfigError(
                "Falta configurar GEMINI_API_KEY en el archivo .env para usar el Asistente IA."
            )
        from google import genai

        return genai.Client(api_key=self.config.gemini_api_key)

    def _traducir_error(self, exc: Exception) -> Exception:
        if isinstance(exc, (AsistenteConfigError, AsistenteQuotaError, AsistenteProviderError)):
            return exc
        codigo = getattr(exc, "code", None)
        mensaje = str(exc)
        upper = mensaje.upper()
        if codigo == 429 or "429" in upper or "RESOURCE_EXHAUSTED" in upper or "QUOTA" in upper:
            return AsistenteQuotaError(
                "Se alcanzó temporalmente el límite de cuota (RPM) de Gemini. Intenta en unos segundos."
            )
        if codigo in (401, 403) or "API_KEY_INVALID" in upper or "PERMISSION_DENIED" in upper:
            return AsistenteConfigError(
                "La clave GEMINI_API_KEY configurada no es válida o carece de permisos."
            )
        return AsistenteProviderError(f"Error al comunicarse con Gemini: {mensaje}")

    def generar_con_herramientas(
        self,
        system_prompt: str,
        user_prompt: str,
        tools_map: Dict[str, Callable[..., Any]],
        max_rounds: int = 3,
    ) -> Tuple[str, List[TrazaHerramienta]]:
        from google.genai import types

        client = self._get_client()
        contents: List[types.Content] = [
            types.Content(role="user", parts=[types.Part.from_text(text=user_prompt)])
        ]
        trazas: List[TrazaHerramienta] = []

        cfg_tools = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=self.config.temperature,
            tools=list(tools_map.values()),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )

        try:
            for _ in range(max_rounds):
                resp = client.models.generate_content(
                    model=self.config.chat_model,
                    contents=contents,
                    config=cfg_tools,
                )
                calls = getattr(resp, "function_calls", None) or []
                if not calls:
                    return (resp.text or "").strip(), trazas

                if resp.candidates and resp.candidates[0].content:
                    contents.append(resp.candidates[0].content)

                tool_parts: List[types.Part] = []
                for call in calls:
                    nombre = call.name or ""
                    args = dict(call.args or {})
                    fn = tools_map.get(nombre)
                    if fn is None:
                        salida: Any = {"error": f"Herramienta desconocida: {nombre}"}
                    else:
                        try:
                            salida = fn(**args)
                        except Exception as err:
                            salida = {"error": str(err)}

                    trazas.append(
                        TrazaHerramienta(
                            herramienta=nombre,
                            argumentos=json.dumps(args, ensure_ascii=False),
                            resumen_resultado=_resumir_resultado(salida),
                        )
                    )
                    tool_parts.append(
                        types.Part.from_function_response(
                            name=nombre,
                            response={"result": salida},
                        )
                    )
                contents.append(types.Content(role="user", parts=tool_parts))

            # Ronda final de síntesis sin herramientas si se agotaron los turnos de tool calling
            resp_final = client.models.generate_content(
                model=self.config.chat_model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=self.config.temperature,
                ),
            )
            return (resp_final.text or "").strip(), trazas
        except Exception as exc:
            raise self._traducir_error(exc) from exc

    def generar_estructurado(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: Type[T],
    ) -> T:
        from google.genai import types

        client = self._get_client()
        cfg = types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=self.config.temperature,
            response_mime_type="application/json",
            response_schema=response_schema,
        )
        try:
            resp = client.models.generate_content(
                model=self.config.chat_model,
                contents=user_prompt,
                config=cfg,
            )
            parsed = getattr(resp, "parsed", None)
            if isinstance(parsed, response_schema):
                return parsed
            return response_schema.model_validate_json(resp.text or "{}")
        except Exception as exc:
            raise self._traducir_error(exc) from exc

    def embed_texts(self, texts: List[str]) -> np.ndarray:
        client = self._get_client()
        try:
            resp = client.models.embed_content(
                model=self.config.embedding_model,
                contents=texts,
            )
            vectores = [item.values for item in resp.embeddings]
            return np.asarray(vectores, dtype=np.float32)
        except Exception as exc:
            raise self._traducir_error(exc) from exc
