from __future__ import annotations

from functools import lru_cache

from app.core.settings import get_settings
from app.memory.repository import MemoryRepository
from app.memory.sqlite import SQLiteClient


@lru_cache(maxsize=1)
def get_memory_repo() -> MemoryRepository:
    settings = get_settings()
    client = SQLiteClient(settings.sqlite_path)
    client.init_db()
    return MemoryRepository(client)
