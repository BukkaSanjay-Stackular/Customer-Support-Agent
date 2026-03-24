from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from app.core.settings import Settings, get_settings
from app.rag.embeddings import get_embeddings


def _index_dir(settings: Settings, index_name: str) -> Path:
    return Path(settings.faiss_dir) / index_name


def load_index(index_name: str, settings: Settings | None = None) -> Optional[FAISS]:
    """Load a FAISS index by name; returns None if missing."""

    settings = settings or get_settings()
    idx_dir = _index_dir(settings, index_name)
    if not idx_dir.exists():
        return None

    dir_mtime = _dir_mtime(idx_dir)
    return _load_index_cached(str(idx_dir), settings.embedding_model_name, dir_mtime)


def _dir_mtime(path: Path) -> float:
    # Max mtime across files in the directory; used to invalidate cache.
    mtimes: List[float] = []
    try:
        for child in path.iterdir():
            if child.is_file():
                mtimes.append(child.stat().st_mtime)
    except FileNotFoundError:
        return 0.0
    return max(mtimes, default=0.0)


@lru_cache(maxsize=16)
def _load_index_cached(idx_dir: str, embedding_model_name: str, dir_mtime: float) -> FAISS:
    # dir_mtime is part of the cache key to auto-invalidate when files change.
    _ = dir_mtime
    embeddings = get_embeddings(embedding_model_name)
    return FAISS.load_local(idx_dir, embeddings, allow_dangerous_deserialization=True)


def save_index(index_name: str, vs: FAISS, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    idx_dir = _index_dir(settings, index_name)
    idx_dir.mkdir(parents=True, exist_ok=True)
    vs.save_local(str(idx_dir))


def build_index(index_name: str, docs: List[Document], settings: Settings | None = None) -> FAISS:
    settings = settings or get_settings()
    embeddings = get_embeddings(settings.embedding_model_name)
    return FAISS.from_documents(docs, embeddings)
