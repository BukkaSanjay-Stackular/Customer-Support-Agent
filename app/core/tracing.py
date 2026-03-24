from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv

from app.core.settings import Settings, get_settings


def _set_if_missing(key: str, value: str) -> None:
    if not value:
        return
    if os.environ.get(key):
        return
    os.environ[key] = value


def configure_tracing(settings: Settings | None = None) -> None:
    """Enable LangSmith tracing for LangChain/LangGraph.

    Why this exists:
    - `pydantic-settings` reads `.env` for our app config, but LangChain reads
      tracing credentials from real environment variables.
    - Users often set `LANGSMITH_*` vars; LangChain tooling expects `LANGCHAIN_*`.

    This function loads `.env` and mirrors `LANGSMITH_*` to `LANGCHAIN_*`.
    """

    # Ensure `.env` variables are present in os.environ for third-party SDKs.
    load_dotenv(override=False)

    settings = settings or get_settings()

    tracing_flag = str(getattr(settings, "langsmith_tracing", "") or "").strip().lower()
    tracing_enabled = tracing_flag in {"1", "true", "yes", "on"}

    if tracing_enabled:
        _set_if_missing("LANGSMITH_TRACING", "true")
        _set_if_missing("LANGCHAIN_TRACING_V2", "true")

    # API key
    api_key = str(getattr(settings, "langsmith_api_key", "") or "").strip()
    _set_if_missing("LANGSMITH_API_KEY", api_key)
    _set_if_missing("LANGCHAIN_API_KEY", api_key)

    # Endpoint
    endpoint = str(getattr(settings, "langsmith_endpoint", "") or "").strip()
    _set_if_missing("LANGSMITH_ENDPOINT", endpoint)
    _set_if_missing("LANGCHAIN_ENDPOINT", endpoint)

    # Project
    project = str(getattr(settings, "langsmith_project", "") or "").strip().strip('"')
    _set_if_missing("LANGSMITH_PROJECT", project)
    _set_if_missing("LANGCHAIN_PROJECT", project)


@lru_cache(maxsize=1)
def get_langsmith_client() -> object | None:
    """Return a LangSmith client if available and configured."""

    try:
        from langsmith import Client  # type: ignore
    except Exception:
        return None

    api_key = (os.environ.get("LANGSMITH_API_KEY") or os.environ.get("LANGCHAIN_API_KEY") or "").strip()
    if not api_key:
        return None

    try:
        return Client()
    except Exception:
        return None
