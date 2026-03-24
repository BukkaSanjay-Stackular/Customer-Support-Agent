from __future__ import annotations

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class ToolResult(BaseModel):
    """Normalized tool result returned by tool functions."""

    ok: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
