from __future__ import annotations

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class RetrievedDoc(BaseModel):
    """A retrieved document chunk."""

    page_content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    score: Optional[float] = None
