from fastapi import APIRouter, Request, status

from app.api.deps import CurrentUserDep, DbSessionDep, SettingsDep
from app.core.rate_limit import (
    extrair_ip_cliente_confiavel,
    login_rate_limiter,
    password_change_rate_limiter,
)
from app.schemas.auth import AlterarPropriaSenhaRequest, LoginRequest, TokenResponse
from app.schemas.usuarios import UsuarioOutput
from app.services.auth_service import alterar_propria_senha, autenticar_usuario

router = APIRouter(tags=["Autenticação e Perfil"])


@router.post("/auth/login", response_model=TokenResponse)
def login(
    dados: LoginRequest,
    request: Request,
    session: DbSessionDep,
    settings: SettingsDep,
) -> TokenResponse:
    """Autentica usuário corporativo aplicando rate limiting por IP remoto confiável."""
    ip_cliente = extrair_ip_cliente_confiavel(request)
    login_rate_limiter.verificar_e_registrar(ip_cliente)

    token, expires_in, usuario = autenticar_usuario(
        session,
        dados=dados,
        settings=settings,
        ip_origem=ip_cliente,
    )
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        usuario=UsuarioOutput.model_validate(usuario),
    )


@router.get("/perfil", response_model=UsuarioOutput)
def obter_meu_perfil(usuario_atual: CurrentUserDep) -> UsuarioOutput:
    """Retorna os dados funcionais do titular autenticado."""
    return UsuarioOutput.model_validate(usuario_atual)


@router.patch("/perfil/senha", status_code=status.HTTP_204_NO_CONTENT)
def atualizar_minha_senha(
    dados: AlterarPropriaSenhaRequest,
    request: Request,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> None:
    """Altera exclusivamente a própria senha mediante comprovação da senha atual."""
    ip_cliente = extrair_ip_cliente_confiavel(request)
    password_change_rate_limiter.verificar_e_registrar(f"user:{usuario_atual.id}")
    password_change_rate_limiter.verificar_e_registrar(f"ip:{ip_cliente}")
    alterar_propria_senha(
        session,
        ator=usuario_atual,
        dados=dados,
        ip_origem=ip_cliente,
    )
