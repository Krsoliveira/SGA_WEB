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
    ("Cache-Control", "no-store"),
)
_API_CSP_HEADER: tuple[str, str] = (
    "Content-Security-Policy",
    "default-src 'none'; frame-ancestors 'none'",
)
_HSTS_HEADER: tuple[str, str] = (
    "Strict-Transport-Security",
    "max-age=63072000; includeSubDomains",
)


class SecurityHeadersMiddleware:
    """Middleware ASGI puro que aplica cabeçalhos defensivos em todas as respostas HTTP."""

    def __init__(
        self,
        app: ASGIApp,
        *,
        enable_hsts: bool = False,
        docs_paths: tuple[str, ...] = (),
    ) -> None:
        self.app = app
        self.enable_hsts = enable_hsts
        self._docs_paths = frozenset(docs_paths)
        self._base_headers: tuple[tuple[str, str], ...] = (
            (*_SECURITY_HEADERS, _HSTS_HEADER) if enable_hsts else _SECURITY_HEADERS
        )

    def _aplicar_cabecalhos(self, headers: MutableHeaders, *, path: str) -> None:
        for nome, valor in self._base_headers:
            headers.setdefault(nome, valor)
        if path not in self._docs_paths:
            headers.setdefault(_API_CSP_HEADER[0], _API_CSP_HEADER[1])

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        response_started = False

        async def send_with_security_headers(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
                headers = MutableHeaders(scope=message)
                self._aplicar_cabecalhos(headers, path=path)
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
            self._aplicar_cabecalhos(response.headers, path=path)
            await response(scope, receive, send)
