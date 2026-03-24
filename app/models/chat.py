from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """API request for a chat turn."""

    message: str = Field(min_length=1)
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    """API response for a chat turn."""

    conversation_id: str
    response: str
    intent: str
    confidence: float
    escalate: bool
    trace_id: Optional[str] = None
    handoff_note: Optional[str] = None
