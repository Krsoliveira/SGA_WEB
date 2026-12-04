import logging

from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import HTTP_DEFAULT_DETAILS_PT, HTTP_TITLES_PT, build_problem_response

logger = logging.getLogger("sga.security")

_SECURITY_HEADERS: tuple[tuple[str, str], ...] = (
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "DENY"),
    ("Referrer-Policy", "strict-origin-when-cross-origin"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
)
_HSTS_HEADER: tuple[str, str] = (
    "Strict-Transport-Security",
    "max-age=63072000; includeSubDomains",
)


class SecurityHeadersMiddleware:
    """Middleware ASGI puro que aplica cabeçalhos defensivos em todas as respostas HTTP."""

    def __init__(self, app: ASGIApp, *, is_production: bool = False) -> None:
        self.app = app
        self.is_production = is_production
        self._headers: tuple[tuple[str, str], ...] = (
            (*_SECURITY_HEADERS, _HSTS_HEADER) if is_production else _SECURITY_HEADERS
        )

    def _aplicar_cabecalhos(self, headers: MutableHeaders) -> None:
        for nome, valor in self._headers:
            headers.setdefault(nome, valor)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        response_started = False

        async def send_with_security_headers(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
                headers = MutableHeaders(scope=message)
                self._aplicar_cabecalhos(headers)
            await send(message)

        try:
            await self.app(scope, receive, send_with_security_headers)
        except Exception as exc:
            if response_started:
                raise
            request = Request(scope, receive=receive)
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
            self._aplicar_cabecalhos(response.headers)
            await response(scope, receive, send)
