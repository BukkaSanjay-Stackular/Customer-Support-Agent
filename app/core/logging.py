from __future__ import annotations

import logging


def _coerce_level(level: str | int | None) -> int:
    if isinstance(level, int):
        return level
    text = str(level or "INFO").strip().upper()
    return getattr(logging, text, logging.INFO)


def configure_logging(level: str | int = "INFO") -> None:
    """Configure basic application logging.

    Production notes:
    - No secrets in logs.
    - A single consistent format for API + graph + workers.
    """

    resolved = _coerce_level(level)
    logging.basicConfig(level=resolved, format="%(asctime)s %(levelname)s %(name)s - %(message)s")

    # Keep uvicorn loggers aligned with our root level.
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logging.getLogger(name).setLevel(resolved)
