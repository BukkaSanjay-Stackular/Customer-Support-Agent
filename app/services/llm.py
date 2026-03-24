from __future__ import annotations

from functools import lru_cache
from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.settings import Settings, get_settings


def _provider(settings: Settings) -> str:
    p = (settings.llm_provider or "auto").strip().lower()
    if p not in {"auto", "gemini", "ollama"}:
        raise ValueError("LLM_PROVIDER must be one of: auto, gemini, ollama")
    if p == "auto":
        return "gemini" if settings.google_api_key else "ollama"
    return p


@lru_cache(maxsize=8)
def _cached_gemini(model: str, api_key: str) -> Any:
    if not api_key:
        raise ValueError("GOOGLE_API_KEY is not set")
    # request_timeout avoids 30s+ hangs on network/remote slowness.
    return ChatGoogleGenerativeAI(
        model=model,
        temperature=0,
        api_key=api_key,
        request_timeout=12.0,
        retries=2,
    )


@lru_cache(maxsize=8)
def _cached_ollama(model: str, base_url: str) -> Any:
    try:
        from langchain_ollama import ChatOllama  # type: ignore
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"langchain-ollama is not installed or failed to import: {e}")
    return ChatOllama(model=model, base_url=base_url, temperature=0)


def get_llm(settings: Settings | None = None) -> Any:
    """Return a cached chat LLM.

    IMPORTANT: do not cache on the Settings object itself (unhashable).
    """

    settings = settings or get_settings()
    provider = _provider(settings)

    if provider == "gemini":
        return _cached_gemini(settings.gemini_model, settings.google_api_key)

    # Ollama
    if not settings.ollama_model:
        raise ValueError(
            "OLLAMA_MODEL is not set (run `ollama list` and set OLLAMA_MODEL to one of the listed names)"
        )
    return _cached_ollama(settings.ollama_model, settings.ollama_base_url)


def llm_diagnostics(settings: Settings | None = None) -> dict:
    settings = settings or get_settings()
    provider = _provider(settings)
    if provider == "gemini":
        return {"provider": "gemini", "model": settings.gemini_model}
    return {"provider": "ollama", "model": settings.ollama_model, "base_url": settings.ollama_base_url}
