from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import os
from typing import Any, Dict, Optional

import pandas as pd

from app.core.settings import Settings, get_settings


@dataclass(frozen=True)
class ExcelRepository:
    """Repository that reads mock tool data from a single Excel workbook."""

    workbook_path: str

    def _fallback_path(self) -> str:
        # Matches ingest.py fallback naming: <stem>.generated<suffix>
        if self.workbook_path.lower().endswith(".xlsx"):
            return self.workbook_path[:-5] + ".generated.xlsx"
        return self.workbook_path + ".generated.xlsx"

    def _load_sheet(self, sheet_name: str) -> pd.DataFrame:
        path = self.workbook_path
        try:
            mtime = os.path.getmtime(path)
            return _read_sheet_cached(path, sheet_name, mtime)
        except PermissionError:
            # If the workbook is open in Excel, Windows may deny access. Use fallback if present.
            path = self._fallback_path()
            mtime = os.path.getmtime(path)
            return _read_sheet_cached(path, sheet_name, mtime)
        except FileNotFoundError:
            # Surface a clean error when neither primary nor fallback exists.
            raise

    def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        df = self._load_sheet("orders")
        matches = df[df["order_id"].astype(str) == str(order_id)]
        if matches.empty:
            return None
        return matches.iloc[0].to_dict()

    def get_refund(self, order_id: str) -> Optional[Dict[str, Any]]:
        df = self._load_sheet("refunds")
        matches = df[df["order_id"].astype(str) == str(order_id)]
        if matches.empty:
            return None
        return matches.iloc[0].to_dict()

    def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        df = self._load_sheet("users")
        matches = df[df["user_id"].astype(str) == str(user_id)]
        if matches.empty:
            return None
        return matches.iloc[0].to_dict()


@lru_cache(maxsize=1)
def get_excel_repo(settings: Settings | None = None) -> ExcelRepository:
    settings = settings or get_settings()
    return ExcelRepository(workbook_path=settings.excel_workbook_path)


@lru_cache(maxsize=32)
def _read_sheet_cached(path: str, sheet_name: str, mtime: float) -> pd.DataFrame:
    # mtime is part of the cache key to auto-invalidate when the file changes.
    _ = mtime
    return pd.read_excel(path, sheet_name=sheet_name, engine="openpyxl")
