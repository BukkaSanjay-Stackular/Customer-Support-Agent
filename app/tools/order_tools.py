from __future__ import annotations

from typing import Any, Dict

from app.models.tools import ToolResult
from app.services.excel_repository import get_excel_repo


def track_order(order_id: str) -> Dict[str, Any]:
    """Mock: track an order via Excel lookup (exact match)."""

    repo = get_excel_repo()
    row = repo.get_order(order_id)
    if row is None:
        return ToolResult(ok=False, data=None, error="NOT_FOUND").model_dump()
    return ToolResult(ok=True, data=row, error=None).model_dump()


def get_refund_status(order_id: str) -> Dict[str, Any]:
    """Mock: fetch refund status via Excel lookup (exact match)."""

    repo = get_excel_repo()
    row = repo.get_refund(order_id)
    if row is None:
        return ToolResult(ok=False, data=None, error="NOT_FOUND").model_dump()
    return ToolResult(ok=True, data=row, error=None).model_dump()
