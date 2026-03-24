from __future__ import annotations

import logging
import time
import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.api.chat import router as chat_router
from app.api.health import router as health_router
from app.core.logging import configure_logging
from app.core.settings import get_settings

settings = get_settings()
configure_logging(settings.log_level)

logger = logging.getLogger(__name__)

app = FastAPI(title="Autonomous Customer Support Agent System")


@app.middleware("http")
async def add_request_context(request: Request, call_next):
	request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
	start = time.perf_counter()
	try:
		response: Response = await call_next(request)
	finally:
		elapsed_ms = int((time.perf_counter() - start) * 1000)
		logger.info(
			"request completed",
			extra={
				"request_id": request_id,
				"method": request.method,
				"path": request.url.path,
				"elapsed_ms": elapsed_ms,
			},
		)
	response.headers["x-request-id"] = request_id
	return response


origins = [o.strip() for o in (settings.cors_allow_origins or "").split(",") if o.strip()]
if origins:
	app.add_middleware(
		CORSMiddleware,
		allow_origins=origins,
		allow_credentials=True,
		allow_methods=["*"],
		allow_headers=["*"],
	)

app.include_router(health_router)
app.include_router(chat_router)
