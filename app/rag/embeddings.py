from __future__ import annotations

from functools import lru_cache

try:
    from langchain_huggingface import HuggingFaceEmbeddings  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover
    from langchain_community.embeddings import HuggingFaceEmbeddings

from app.core.settings import get_settings


@lru_cache(maxsize=4)
def get_embeddings(model_name: str | None = None) -> HuggingFaceEmbeddings:
    """Return a cached embeddings model.

    Cached by model name to keep the cache key hashable.
    """

    settings = get_settings()
    name = model_name or settings.embedding_model_name
    return HuggingFaceEmbeddings(model_name=name)
