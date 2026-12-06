from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import DadosInvalidosError, NaoAutenticadoError
from app.core.security import (
    MENSAGEM_CREDENCIAIS_INVALIDAS,
    criar_access_token,
    gerar_hash_senha,
    verificar_senha,
    verificar_senha_tempo_constante,
)
from app.models.entities import Usuario
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.repositories.usuarios_repo import buscar_usuario_por_identificador
from app.schemas.auth import AlterarPropriaSenhaRequest, LoginRequest


def autenticar_usuario(
    session: Session,
    *,
    dados: LoginRequest,
    settings: Settings,
    ip_origem: str,
) -> tuple[str, int, Usuario]:
    """Autentica credenciais com Argon2id em tempo constante e registra trilha de acesso."""
    usuario = buscar_usuario_por_identificador(session, dados.identificador)
    senha_valida = verificar_senha_tempo_constante(
        dados.senha,
        usuario.senha_hash if usuario is not None else None,
    )

    if usuario is None or not senha_valida or not usuario.ativo:
        raise NaoAutenticadoError(MENSAGEM_CREDENCIAIS_INVALIDAS)

    token, expires_in = criar_access_token(
        usuario_id=usuario.id,
        role=usuario.role,
        token_version=usuario.token_version,
        settings=settings,
    )
    registrar_trilha_auditoria(
        session,
        entidade="Usuario",
        entidade_id=usuario.id,
        acao="LOGIN_SUCESSO",
        ator_id=usuario.id,
        detalhes={"ip_origem": ip_origem},
    )
    session.commit()
    return token, expires_in, usuario


def alterar_propria_senha(
    session: Session,
    *,
    ator: Usuario,
    dados: AlterarPropriaSenhaRequest,
    ip_origem: str,
) -> None:
    """Altera exclusivamente a senha do titular autenticado após validar a senha atual."""
    if not verificar_senha(dados.senha_atual, ator.senha_hash):
        raise DadosInvalidosError("A senha atual informada está incorreta.")

    ator.senha_hash = gerar_hash_senha(dados.nova_senha)
    ator.token_version += 1
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Usuario",
        entidade_id=ator.id,
        acao="ALTERAR_PROPRIA_SENHA",
        ator_id=ator.id,
        detalhes={"ip_origem": ip_origem},
    )
    session.commit()
