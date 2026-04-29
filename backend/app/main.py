"""Punto de entrada de la aplicación FastAPI.

Monta:
- Middleware de CORS + request-id + logging estructurado.
- Handler global de errores.
- GET  /health                          → health-check.
- Todos los endpoints de dominio bajo   /api/v1

En el lifespan:
  1. Configura logging.
  2. Crea tablas y siembra categorías.
  3. Carga el artefacto ML (si existe) y registra la ModelVersion activa.
"""
from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.v1 import router as api_v1_router
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.init_db import init_db
from app.db.session import SessionLocal
from app.ml.classifier import ClassifierService
from app.schemas.common import ErrorResponse, HealthResponse
from app.services import model_version_service


configure_logging()
log = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Inicialización y apagado limpio del servicio."""
    log.info("app.startup", env=settings.app_env, version=__version__)

    # 1. BD + seed
    init_db()

    # 2. ClassifierService (tolerante si el modelo aún no existe en disco)
    artifact_path = settings.ml_artifacts_dir / f"{settings.ml_active_model}.joblib"
    classifier = ClassifierService(artifact_path=artifact_path, max_chars=settings.ml_max_input_chars)

    try:
        classifier.load()
        app.state.classifier = classifier
        app.state.model_loaded = True
        app.state.model_version = classifier.version

        # Registrar/actualizar la ModelVersion activa en BD.
        with SessionLocal() as db:
            model_version_service.ensure_active_model_version(
                db,
                version=classifier.version,
                algorithm=classifier.algorithm,
                artifact_path=artifact_path,
            )
    except FileNotFoundError as exc:
        app.state.classifier = None
        app.state.model_loaded = False
        app.state.model_version = None
        log.warning("app.model_missing", path=str(artifact_path), reason=str(exc))

    yield

    log.info("app.shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "SI-CAD — Sistema Inteligente de Clasificación Automática de Datos y Documentos. "
            "API REST que recibe texto y devuelve la categoría predicha con su nivel de confianza."
        ),
        debug=settings.app_debug,
        lifespan=lifespan,
    )

    # ── Middleware ──
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id, path=request.url.path)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # ── Handlers de error ──
    @app.exception_handler(HTTPException)
    async def _http_exc(_: Request, exc: HTTPException) -> JSONResponse:
        # Si el detail ya es un dict con error/message, lo respetamos;
        # si es string, lo envolvemos en el esquema estándar.
        if isinstance(exc.detail, dict):
            content = exc.detail
        else:
            content = ErrorResponse(
                error="http_error",
                message=str(exc.detail),
            ).model_dump()
        return JSONResponse(status_code=exc.status_code, content=content)

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
        log.exception("app.unhandled_error", error=str(exc))
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                error="internal_error",
                message="Ocurrió un error interno. Intenta nuevamente.",
            ).model_dump(),
        )

    # ── Endpoints ──
    @app.get("/health", response_model=HealthResponse, tags=["meta"])
    async def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            app_name=settings.app_name,
            app_env=settings.app_env,
            model_loaded=getattr(app.state, "model_loaded", False),
            model_version=getattr(app.state, "model_version", None),
        )

    app.include_router(api_v1_router, prefix="/api/v1")

    return app


app = create_app()
