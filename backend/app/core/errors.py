import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("sga.errors")

PROBLEM_JSON_MEDIA_TYPE = "application/problem+json"
PROBLEM_BASE_URI = "https://sga.internal/problems"

HTTP_TITLES_PT: dict[int, tuple[str, str]] = {
    400: ("dados-invalidos", "Requisição inválida"),
    401: ("nao-autenticado", "Não autenticado"),
    403: ("acesso-negado", "Acesso negado"),
    404: ("recurso-nao-encontrado", "Recurso não encontrado"),
    405: ("metodo-nao-permitido", "Método HTTP não permitido"),
    409: ("conflito-de-estado", "Conflito de estado"),
    413: ("payload-muito-grande", "Tamanho máximo excedido"),
    422: ("erro-de-validacao", "Erro de validação dos dados"),
    429: ("limite-excedido", "Limite de requisições excedido"),
    500: ("erro-interno", "Erro interno do servidor"),
}

HTTP_DEFAULT_DETAILS_PT: dict[int, str] = {
    400: "Os dados enviados não puderam ser processados.",
    401: "Autenticação obrigatória para acessar este recurso.",
    403: "Você não possui permissão para realizar esta operação.",
    404: "O recurso solicitado não foi encontrado.",
    405: "O método HTTP utilizado não é suportado nesta rota.",
    409: "A operação conflita com o estado atual do registro.",
    413: "O conteúdo enviado ultrapassa o tamanho máximo permitido.",
    422: "Verifique os campos inválidos e tente novamente.",
    429: "Muitas tentativas em curto intervalo. Aguarde antes de tentar novamente.",
    500: "Ocorreu um erro interno inesperado. Tente novamente em instantes.",
}


class AppError(Exception):
    """Exceção base de aplicação convertida em Problem Details (RFC 9457)."""

    def __init__(
        self,
        detail: str,
        *,
        status_code: int = 400,
        slug: str | None = None,
        title: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(detail)
        default_slug, default_title = HTTP_TITLES_PT.get(
            status_code, ("erro-de-aplicacao", "Erro na requisição")
        )
        self.status_code = status_code
        self.slug = slug or default_slug
        self.title = title or default_title
        self.detail = detail
        self.headers = headers or {}


class DadosInvalidosError(AppError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail, status_code=400)


class NaoAutenticadoError(AppError):
    def __init__(self, detail: str = HTTP_DEFAULT_DETAILS_PT[401]) -> None:
        super().__init__(
            detail,
            status_code=401,
            headers={"WWW-Authenticate": "Bearer"},
        )


class AcessoNegadoError(AppError):
    def __init__(self, detail: str = HTTP_DEFAULT_DETAILS_PT[403]) -> None:
        super().__init__(detail, status_code=403)


class RecursoNaoEncontradoError(AppError):
    def __init__(self, detail: str = HTTP_DEFAULT_DETAILS_PT[404]) -> None:
        super().__init__(detail, status_code=404)


class ConflitoDeEstadoError(AppError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail, status_code=409)


class PayloadMuitoGrandeError(AppError):
    def __init__(self, detail: str = HTTP_DEFAULT_DETAILS_PT[413]) -> None:
        super().__init__(detail, status_code=413)


class RegraDeNegocioError(AppError):
    def __init__(self, detail: str) -> None:
        super().__init__(
            detail,
            status_code=422,
            slug="regra-de-negocio",
            title="Violação de regra de negócio",
        )


class LimiteDeRequisicoesError(AppError):
    def __init__(
        self,
        retry_after_seconds: int,
        detail: str = HTTP_DEFAULT_DETAILS_PT[429],
    ) -> None:
        super().__init__(
            detail,
            status_code=429,
            headers={"Retry-After": str(max(1, retry_after_seconds))},
        )


def build_problem_response(
    request: Request,
    *,
    status_code: int,
    slug: str,
    title: str,
    detail: str,
    headers: dict[str, str] | None = None,
    extra: dict[str, Any] | None = None,
) -> JSONResponse:
    """Constrói resposta JSON estritamente aderente à RFC 9457."""
    payload: dict[str, Any] = {
        "type": f"{PROBLEM_BASE_URI}/{slug}",
        "title": title,
        "status": status_code,
        "detail": detail,
        "instance": str(request.url.path),
    }
    if extra:
        payload.update(extra)
    return JSONResponse(
        status_code=status_code,
        content=payload,
        media_type=PROBLEM_JSON_MEDIA_TYPE,
        headers=headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Registra tratadores globais para impedir vazamento de detalhes internos."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return build_problem_response(
            request,
            status_code=exc.status_code,
            slug=exc.slug,
            title=exc.title,
            detail=exc.detail,
            headers=exc.headers,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        slug, title = HTTP_TITLES_PT.get(exc.status_code, ("erro-http", "Erro na requisição"))
        detail = (
            exc.detail
            if isinstance(exc.detail, str) and exc.status_code not in (404, 405, 500)
            else HTTP_DEFAULT_DETAILS_PT.get(exc.status_code, "Não foi possível concluir a ação.")
        )
        headers = dict(exc.headers) if exc.headers else None
        return build_problem_response(
            request,
            status_code=exc.status_code,
            slug=slug,
            title=title,
            detail=detail,
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        erros_campos = []
        for item in exc.errors():
            loc = [str(parte) for parte in item.get("loc", ()) if parte != "body"]
            erros_campos.append(
                {
                    "field": ".".join(loc) if loc else "payload",
                    "message": item.get("msg", "Valor inválido."),
                }
            )
        slug, title = HTTP_TITLES_PT[422]
        return build_problem_response(
            request,
            status_code=422,
            slug=slug,
            title=title,
            detail=HTTP_DEFAULT_DETAILS_PT[422],
            extra={"errors": erros_campos},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "Erro inesperado ao processar %s %s",
            request.method,
            request.url.path,
            exc_info=exc,
        )
        slug, title = HTTP_TITLES_PT[500]
        return build_problem_response(
            request,
            status_code=500,
            slug=slug,
            title=title,
            detail=HTTP_DEFAULT_DETAILS_PT[500],
        )
