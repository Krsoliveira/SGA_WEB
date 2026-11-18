from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from app.api.authorization import GestorOrganizacionalDep
from app.api.deps import CurrentUserDep, DbSessionDep
from app.domain.enums import StatusPOP
from app.repositories.query_utils import DEFAULT_PAGE_SIZE
from app.schemas.common import PaginaResponse
from app.schemas.pops import (
    POPCreateRequest,
    POPDetalheOutput,
    POPResumoOutput,
    POPSubstituirPassosRequest,
    POPUpdateRequest,
)
from app.services.pops_service import (
    arquivar_pop,
    atualizar_metadados_pop,
    criar_pop,
    devolver_pop_para_rascunho,
    excluir_pop_rascunho,
    listar_pops,
    obter_pop_detalhe,
    publicar_pop,
    submeter_pop_para_revisao,
    substituir_passos_pop,
)

router = APIRouter(prefix="/pops", tags=["POPs"])


@router.get("", response_model=PaginaResponse[POPResumoOutput])
def get_pops(
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    busca: Annotated[str | None, Query(max_length=120)] = None,
    categoria_id: Annotated[int | None, Query(gt=0)] = None,
    status_filtro: Annotated[StatusPOP | None, Query(alias="status")] = None,
) -> PaginaResponse[POPResumoOutput]:
    resultado = listar_pops(
        session,
        ator=usuario_atual,
        page=page,
        size=size,
        busca=busca,
        categoria_id=categoria_id,
        status=status_filtro,
    )
    itens = [POPResumoOutput.model_validate(item) for item in resultado.items]
    return PaginaResponse.from_resultado(resultado, itens)


@router.get("/{pop_id}", response_model=POPDetalheOutput)
def get_pop(
    pop_id: Annotated[int, Path(gt=0)],
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> POPDetalheOutput:
    pop = obter_pop_detalhe(session, ator=usuario_atual, pop_id=pop_id)
    return POPDetalheOutput.model_validate(pop)


@router.post("", response_model=POPDetalheOutput, status_code=status.HTTP_201_CREATED)
def post_pop(
    dados: POPCreateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> POPDetalheOutput:
    pop = criar_pop(session, ator=usuario_atual, dados=dados)
    return POPDetalheOutput.model_validate(pop)


@router.patch("/{pop_id}", response_model=POPDetalheOutput)
def patch_pop(
    pop_id: Annotated[int, Path(gt=0)],
    dados: POPUpdateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> POPDetalheOutput:
    pop = atualizar_metadados_pop(
        session,
        ator=usuario_atual,
        pop_id=pop_id,
        dados=dados,
    )
    return POPDetalheOutput.model_validate(pop)


@router.put("/{pop_id}/passos", response_model=POPDetalheOutput)
def put_passos_pop(
    pop_id: Annotated[int, Path(gt=0)],
    dados: POPSubstituirPassosRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> POPDetalheOutput:
    pop = substituir_passos_pop(
        session,
        ator=usuario_atual,
        pop_id=pop_id,
        dados=dados,
    )
    return POPDetalheOutput.model_validate(pop)


@router.post("/{pop_id}/submeter", response_model=POPDetalheOutput)
def post_submeter_pop(
    pop_id: Annotated[int, Path(gt=0)],
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> POPDetalheOutput:
    pop = submeter_pop_para_revisao(session, ator=usuario_atual, pop_id=pop_id)
    return POPDetalheOutput.model_validate(pop)


@router.post("/{pop_id}/publicar", response_model=POPDetalheOutput)
def post_publicar_pop(
    pop_id: Annotated[int, Path(gt=0)],
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> POPDetalheOutput:
    pop = publicar_pop(session, ator=usuario_atual, pop_id=pop_id)
    return POPDetalheOutput.model_validate(pop)


@router.post("/{pop_id}/devolver", response_model=POPDetalheOutput)
def post_devolver_pop(
    pop_id: Annotated[int, Path(gt=0)],
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> POPDetalheOutput:
    pop = devolver_pop_para_rascunho(session, ator=usuario_atual, pop_id=pop_id)
    return POPDetalheOutput.model_validate(pop)


@router.post("/{pop_id}/arquivar", response_model=POPDetalheOutput)
def post_arquivar_pop(
    pop_id: Annotated[int, Path(gt=0)],
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> POPDetalheOutput:
    pop = arquivar_pop(session, ator=usuario_atual, pop_id=pop_id)
    return POPDetalheOutput.model_validate(pop)


@router.delete("/{pop_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pop(
    pop_id: Annotated[int, Path(gt=0)],
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> None:
    excluir_pop_rascunho(session, ator=usuario_atual, pop_id=pop_id)
