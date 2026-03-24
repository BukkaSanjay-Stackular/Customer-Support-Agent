from __future__ import annotations

from typing import Any, Dict

from app.models.tools import ToolResult
from app.services.excel_repository import get_excel_repo


def reset_password(user_id: str) -> Dict[str, Any]:
    """Mock: reset password via Excel lookup (exact match).

    This does not actually reset anything; it returns whether a reset is allowed.
    """

    repo = get_excel_repo()
    row = repo.get_user(user_id)
    if row is None:
        return ToolResult(ok=False, data=None, error="NOT_FOUND").model_dump()

    allowed = bool(row.get("can_reset_password"))
    if not allowed:
        return ToolResult(ok=False, data=row, error="RESET_NOT_ALLOWED").model_dump()

    return ToolResult(ok=True, data=row, error=None).model_dump()
