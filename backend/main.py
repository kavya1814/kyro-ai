"""KYROAI backend — FastAPI application.

Single-service deployment: in production this app also serves the built
React frontend (frontend/dist) so one free Render web service runs the whole
platform. Locally, run the Vite dev server separately (it proxies /api).
"""
from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from config import Settings
from routes import chat, conversations, documents, health
from services.conversation_service import ConversationStore
from services.groq_service import GroqService
from services.external_context import HuggingFaceLegalModels
from utils.errors import ApiError, api_error_handler, error_payload
from utils.rate_limit import RateLimitMiddleware

# Never log API keys, request bodies, or document contents.
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("kyroai")

FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"


def create_app(settings: Settings | None = None, groq_service=None, store=None) -> FastAPI:
    settings = settings or Settings()
    production = settings.environment == "production"
    app = FastAPI(
        title="KYROAI — Indian Legal Intelligence API",
        version="2.0.0",
        description="Legal information and research assistance for Indian law. Not legal advice.",
        docs_url=None if production else "/docs",
        redoc_url=None if production else "/redoc",
        openapi_url=None if production else "/openapi.json",
    )
    app.state.settings = settings
    app.state.groq = groq_service or GroqService(settings)
    app.state.hf_models = HuggingFaceLegalModels(settings)
    app.state.store = store or ConversationStore(
        max_context_messages=settings.max_context_messages,
        max_context_chars=settings.max_context_chars,
    )

    app.add_middleware(RateLimitMiddleware, limit_per_minute=settings.rate_limit_per_minute)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,  # restricted to FRONTEND_URL, never "*"
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Session-Id"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Cache-Control"] = "no-store"
        return response

    app.add_exception_handler(ApiError, api_error_handler)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content=error_payload("validation_error", "The request was invalid. Please check your input and retry."),
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled error")  # exception type/trace only, no payloads
        return JSONResponse(
            status_code=500,
            content=error_payload("internal_error", "Something went wrong on the server. Please retry."),
        )

    app.include_router(health.router)
    app.include_router(chat.router)
    app.include_router(documents.router)
    app.include_router(conversations.router)

    # Serve the built React app when present (production / Render).
    index_html = FRONTEND_DIST / "index.html"
    if index_html.exists():
        assets = FRONTEND_DIST / "assets"
        if assets.exists():
            app.mount("/assets", StaticFiles(directory=assets), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa_fallback(full_path: str):
            candidate = (FRONTEND_DIST / full_path).resolve()
            if (
                full_path
                and FRONTEND_DIST.resolve() in candidate.parents
                and candidate.is_file()
            ):
                return FileResponse(candidate)
            return FileResponse(index_html)
    else:

        @app.get("/", include_in_schema=False)
        async def root():
            return {
                "service": "KYROAI API",
                "message": "Frontend build not found. Run the Vite dev server, or build the frontend for production.",
                "health": "/health",
            }

    return app


app = create_app()

if __name__ == "__main__":
    import os

    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
