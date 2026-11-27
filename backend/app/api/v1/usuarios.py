from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from app.api.authorization import AdminUserDep
from app.api.deps import CurrentUserDep, DbSessionDep
from app.domain.enums import Role
from app.repositories.query_utils import DEFAULT_PAGE_SIZE
from app.schemas.common import PaginaResponse
from app.schemas.usuarios import UsuarioAdminUpdateRequest, UsuarioCreateRequest, UsuarioOutput
from app.services.usuarios_service import (
    atualizar_usuario_admin,
    criar_usuario,
    desativar_usuario_admin,
    listar_usuarios,
    obter_usuario_detalhe,
)

router = APIRouter(prefix="/usuarios", tags=["Usuários"])


@router.get("", response_model=PaginaResponse[UsuarioOutput])
def get_usuarios(
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    busca: Annotated[str | None, Query(max_length=120)] = None,
    role: Annotated[Role | None, Query()] = None,
    ativo: Annotated[bool | None, Query()] = None,
) -> PaginaResponse[UsuarioOutput]:
    resultado = listar_usuarios(
        session,
        ator=usuario_atual,
        page=page,
        size=size,
        busca=busca,
        role=role,
        ativo=ativo,
    )
    itens = [UsuarioOutput.model_validate(u) for u in resultado.items]
    return PaginaResponse.from_resultado(resultado, itens)


@router.get("/{usuario_id}", response_model=UsuarioOutput)
def get_usuario(
    usuario_id: Annotated[int, Path(gt=0)],
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> UsuarioOutput:
    usuario = obter_usuario_detalhe(session, ator=usuario_atual, usuario_id=usuario_id)
    return UsuarioOutput.model_validate(usuario)


@router.post("", response_model=UsuarioOutput, status_code=status.HTTP_201_CREATED)
def post_usuario(
    dados: UsuarioCreateRequest,
    usuario_atual: AdminUserDep,
    session: DbSessionDep,
) -> UsuarioOutput:
    criado = criar_usuario(session, ator=usuario_atual, dados=dados)
    return UsuarioOutput.model_validate(criado)


@router.patch("/{usuario_id}", response_model=UsuarioOutput)
def patch_usuario(
    usuario_id: Annotated[int, Path(gt=0)],
    dados: UsuarioAdminUpdateRequest,
    usuario_atual: AdminUserDep,
    session: DbSessionDep,
) -> UsuarioOutput:
    atualizado = atualizar_usuario_admin(
        session,
        ator=usuario_atual,
        usuario_id=usuario_id,
        dados=dados,
    )
    return UsuarioOutput.model_validate(atualizado)


@router.delete("/{usuario_id}", response_model=UsuarioOutput)
def delete_usuario(
    usuario_id: Annotated[int, Path(gt=0)],
    usuario_atual: AdminUserDep,
    session: DbSessionDep,
) -> UsuarioOutput:
    desativado = desativar_usuario_admin(
        session,
        ator=usuario_atual,
        usuario_id=usuario_id,
    )
    return UsuarioOutput.model_validate(desativado)
