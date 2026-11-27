from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from app.api.authorization import GestorOrganizacionalDep
from app.api.deps import CurrentUserDep, DbSessionDep
from app.repositories.query_utils import DEFAULT_PAGE_SIZE
from app.schemas.cadastros import (
    CategoriaCreateRequest,
    CategoriaOutput,
    CategoriaUpdateRequest,
    FilialCreateRequest,
    FilialOutput,
    FilialUpdateRequest,
)
from app.schemas.common import PaginaResponse
from app.services.cadastros_service import (
    atualizar_categoria,
    atualizar_filial,
    criar_categoria,
    criar_filial,
    desativar_filial,
    listar_categorias,
    listar_filiais,
    obter_filial,
)

router = APIRouter(tags=["Filiais e Categorias"])


@router.get("/filiais", response_model=PaginaResponse[FilialOutput])
def get_filiais(
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    busca: Annotated[str | None, Query(max_length=120)] = None,
    ativa: Annotated[bool | None, Query()] = None,
) -> PaginaResponse[FilialOutput]:
    resultado = listar_filiais(
        session,
        page=page,
        size=size,
        busca=busca,
        ativa=ativa,
    )
    itens = [FilialOutput.model_validate(item) for item in resultado.items]
    return PaginaResponse.from_resultado(resultado, itens)


@router.get("/filiais/{filial_id}", response_model=FilialOutput)
def get_filial(
    filial_id: Annotated[int, Path(gt=0)],
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> FilialOutput:
    filial = obter_filial(session, filial_id=filial_id)
    return FilialOutput.model_validate(filial)


@router.post("/filiais", response_model=FilialOutput, status_code=status.HTTP_201_CREATED)
def post_filial(
    dados: FilialCreateRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> FilialOutput:
    filial = criar_filial(session, ator=usuario_atual, dados=dados)
    return FilialOutput.model_validate(filial)


@router.patch("/filiais/{filial_id}", response_model=FilialOutput)
def patch_filial(
    filial_id: Annotated[int, Path(gt=0)],
    dados: FilialUpdateRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> FilialOutput:
    filial = atualizar_filial(
        session,
        ator=usuario_atual,
        filial_id=filial_id,
        dados=dados,
    )
    return FilialOutput.model_validate(filial)


@router.delete("/filiais/{filial_id}", response_model=FilialOutput)
def delete_filial(
    filial_id: Annotated[int, Path(gt=0)],
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> FilialOutput:
    filial = desativar_filial(session, ator=usuario_atual, filial_id=filial_id)
    return FilialOutput.model_validate(filial)


@router.get("/categorias", response_model=PaginaResponse[CategoriaOutput])
def get_categorias(
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    busca: Annotated[str | None, Query(max_length=120)] = None,
    ativa: Annotated[bool | None, Query()] = None,
) -> PaginaResponse[CategoriaOutput]:
    resultado = listar_categorias(
        session,
        page=page,
        size=size,
        busca=busca,
        ativa=ativa,
    )
    itens = [CategoriaOutput.model_validate(item) for item in resultado.items]
    return PaginaResponse.from_resultado(resultado, itens)


@router.post("/categorias", response_model=CategoriaOutput, status_code=status.HTTP_201_CREATED)
def post_categoria(
    dados: CategoriaCreateRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> CategoriaOutput:
    categoria = criar_categoria(session, ator=usuario_atual, dados=dados)
    return CategoriaOutput.model_validate(categoria)


@router.patch("/categorias/{categoria_id}", response_model=CategoriaOutput)
def patch_categoria(
    categoria_id: Annotated[int, Path(gt=0)],
    dados: CategoriaUpdateRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> CategoriaOutput:
    categoria = atualizar_categoria(
        session,
        ator=usuario_atual,
        categoria_id=categoria_id,
        dados=dados,
    )
    return CategoriaOutput.model_validate(categoria)
