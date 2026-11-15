import logging

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from app.core.errors import HTTP_DEFAULT_DETAILS_PT, HTTP_TITLES_PT, build_problem_response

logger = logging.getLogger("sga.security")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Aplica cabeçalhos HTTP defensivos em todas as respostas, incluindo erros."""

    def __init__(self, app: ASGIApp, *, is_production: bool = False) -> None:
        super().__init__(app)
        self.is_production = is_production

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        try:
            response = await call_next(request)
        except Exception as exc:
            logger.exception(
                "Exceção não tratada interceptada na barreira HTTP (%s %s)",
                request.method,
                request.url.path,
                exc_info=exc,
            )
            slug, title = HTTP_TITLES_PT[500]
            response = build_problem_response(
                request,
                status_code=500,
                slug=slug,
                title=title,
                detail=HTTP_DEFAULT_DETAILS_PT[500],
            )

        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        if self.is_production:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=63072000; includeSubDomains"
            )
        return response
