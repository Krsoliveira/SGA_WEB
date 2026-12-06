from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.auditorias import router as auditorias_router
from app.api.v1.auth import router as auth_router
from app.api.v1.cadastros import router as cadastros_router
from app.api.v1.gestao_siai import router as gestao_siai_router
from app.api.v1.health import router as health_router
from app.api.v1.identidade import router as identidade_router
from app.api.v1.planejamento import router as planejamento_router
from app.api.v1.pops import router as pops_router
from app.api.v1.usuarios import router as usuarios_router
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.security_headers import SecurityHeadersMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
    """Fábrica da aplicação FastAPI com middlewares defensivos e contratos RFC 9457."""
    cfg = settings or get_settings()
    exibir_docs = cfg.environment in ("development", "test")

    app = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        debug=cfg.debug,
        docs_url=f"{cfg.api_v1_prefix}/docs" if exibir_docs else None,
        redoc_url=f"{cfg.api_v1_prefix}/redoc" if exibir_docs else None,
        openapi_url=f"{cfg.api_v1_prefix}/openapi.json" if exibir_docs else None,
    )
    app.state.settings = cfg

    register_exception_handlers(app)

    docs_paths = (
        (
            f"{cfg.api_v1_prefix}/docs",
            f"{cfg.api_v1_prefix}/docs/oauth2-redirect",
            f"{cfg.api_v1_prefix}/redoc",
        )
        if exibir_docs
        else ()
    )
    # SecurityHeadersMiddleware fica interno ao CORSMiddleware para que respostas
    # 4xx/429/500 também recebam cabeçalhos CORS nas origens autorizadas.
    app.add_middleware(
        SecurityHeadersMiddleware,
        enable_hsts=cfg.environment in ("production", "staging"),
        docs_paths=docs_paths,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
        expose_headers=["Retry-After", "Content-Disposition"],
    )

    api_v1 = APIRouter(prefix=cfg.api_v1_prefix)
    api_v1.include_router(health_router)
    api_v1.include_router(auth_router)
    api_v1.include_router(usuarios_router)
    api_v1.include_router(cadastros_router)
    api_v1.include_router(identidade_router)
    api_v1.include_router(pops_router)
    api_v1.include_router(auditorias_router)
    api_v1.include_router(gestao_siai_router)
    api_v1.include_router(planejamento_router)
    app.include_router(api_v1)

    return app
