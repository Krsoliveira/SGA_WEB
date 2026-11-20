"""Dependências FastAPI de autorização por papel (defesa em profundidade na borda HTTP)."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends

from app.api.deps import get_current_user
from app.core.errors import AcessoNegadoError
from app.domain.enums import Role
from app.models.entities import Usuario

MENSAGEM_PAPEL_INSUFICIENTE = (
    "Você não possui permissão para executar esta operação com o seu perfil de acesso."
)


def require_roles(*roles: Role) -> Callable[..., Usuario]:
    """Factory de `Depends` que exige um dos papéis informados (menor privilégio na rota)."""
    permitidos = frozenset(roles)

    def _dependency(usuario: Annotated[Usuario, Depends(get_current_user)]) -> Usuario:
        if usuario.role not in permitidos:
            raise AcessoNegadoError(MENSAGEM_PAPEL_INSUFICIENTE)
        return usuario

    return _dependency


def require_admin(usuario: Annotated[Usuario, Depends(get_current_user)]) -> Usuario:
    """Somente ADMIN."""
    if usuario.role != Role.ADMIN:
        raise AcessoNegadoError(MENSAGEM_PAPEL_INSUFICIENTE)
    return usuario


def require_gestor_organizacional(
    usuario: Annotated[Usuario, Depends(get_current_user)],
) -> Usuario:
    """ADMIN ou MANAGER (cadastros filial/categoria e revisão de POPs)."""
    if usuario.role not in (Role.ADMIN, Role.MANAGER):
        raise AcessoNegadoError(MENSAGEM_PAPEL_INSUFICIENTE)
    return usuario


AdminUserDep = Annotated[Usuario, Depends(require_admin)]
GestorOrganizacionalDep = Annotated[Usuario, Depends(require_gestor_organizacional)]
