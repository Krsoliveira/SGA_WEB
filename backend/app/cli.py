import argparse
import os
import sys
from collections.abc import Sequence

from sqlalchemy.orm import Session

from app.core.database import get_session_factory
from app.core.security import gerar_hash_senha
from app.domain.enums import Role
from app.models.entities import Usuario
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.repositories.usuarios_repo import buscar_usuario_por_identificador
from app.schemas.usuarios import UsuarioCreateRequest


def executar_seed_admin(session: Session, *, env: dict[str, str] | None = None) -> Usuario:
    """Cria o administrador inicial de forma idempotente lendo credenciais do ambiente."""
    origem = env if env is not None else dict(os.environ)
    codigo = origem.get("SGA_ADMIN_CODIGO", "").strip()
    username = origem.get("SGA_ADMIN_USERNAME", "").strip()
    nome = origem.get("SGA_ADMIN_NOME", "").strip()
    senha = origem.get("SGA_ADMIN_SENHA", "")

    if not all((codigo, username, nome, senha)):
        msg = (
            "Defina SGA_ADMIN_CODIGO, SGA_ADMIN_USERNAME, SGA_ADMIN_NOME e SGA_ADMIN_SENHA "
            "no ambiente para executar o bootstrap administrativo."
        )
        raise RuntimeError(msg)

    validado = UsuarioCreateRequest(
        codigo=codigo,
        nome_completo=nome,
        username=username,
        senha=senha,
        role=Role.ADMIN,
        ativo=True,
    )

    existente = buscar_usuario_por_identificador(session, validado.codigo) or (
        buscar_usuario_por_identificador(session, validado.username)
    )
    if existente is not None:
        return existente

    admin = Usuario(
        codigo=validado.codigo,
        nome_completo=validado.nome_completo,
        username=validado.username,
        senha_hash=gerar_hash_senha(validado.senha),
        role=Role.ADMIN,
        ativo=True,
    )
    session.add(admin)
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Usuario",
        entidade_id=admin.id,
        acao="SEED_ADMIN_INICIAL",
        ator_id=admin.id,
        detalhes={"codigo": admin.codigo, "username": admin.username},
    )
    session.commit()
    session.refresh(admin)
    return admin


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Utilitários administrativos do SGA.")
    subparsers = parser.add_subparsers(dest="comando", required=True)
    subparsers.add_parser(
        "seed-admin",
        help="Garante a existência do usuário administrador inicial via variáveis de ambiente.",
    )
    args = parser.parse_args(argv)

    if args.comando == "seed-admin":
        with get_session_factory()() as session:
            executar_seed_admin(session)
        return 0
    return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
