from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from app.api.deps import CurrentUserDep, DbSessionDep
from app.domain.enums import SituacaoPendencia
from app.repositories.query_utils import DEFAULT_PAGE_SIZE
from app.schemas.common import PaginaResponse
from app.schemas.gestao_siai import (
    PendenciaCreateRequest,
    PendenciaOutput,
    PendenciaUpdateRequest,
    RecuperacaoCreateRequest,
    RecuperacaoOutput,
    montar_pendencia_output,
    montar_recuperacao_output,
)
from app.services import gestao_siai_service

router = APIRouter(tags=["Pendências e Recuperações"])

AuditoriaId = Annotated[int, Path(gt=0)]
PendenciaId = Annotated[int, Path(gt=0)]
RecuperacaoId = Annotated[int, Path(gt=0)]


@router.get("/pendencias", response_model=PaginaResponse[PendenciaOutput])
def get_pendencias(
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    filial_id: Annotated[int | None, Query(gt=0)] = None,
    situacao: Annotated[SituacaoPendencia | None, Query()] = None,
    auditoria_origem_id: Annotated[int | None, Query(gt=0)] = None,
) -> PaginaResponse[PendenciaOutput]:
    resultado = gestao_siai_service.listar_pendencias(
        session,
        ator=usuario_atual,
        filial_id=filial_id,
        situacao=situacao,
        auditoria_origem_id=auditoria_origem_id,
        page=page,
        size=size,
    )
    return PaginaResponse.from_resultado(
        resultado,
        [montar_pendencia_output(p) for p in resultado.items],
    )


@router.post(
    "/auditorias/{auditoria_id}/pendencias",
    response_model=PendenciaOutput,
    status_code=status.HTTP_201_CREATED,
)
def post_pendencia(
    auditoria_id: AuditoriaId,
    dados: PendenciaCreateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> PendenciaOutput:
    pendencia = gestao_siai_service.criar_pendencia(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        dados=dados,
    )
    return montar_pendencia_output(pendencia)


@router.patch("/pendencias/{pendencia_id}", response_model=PendenciaOutput)
def patch_pendencia(
    pendencia_id: PendenciaId,
    dados: PendenciaUpdateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> PendenciaOutput:
    pendencia = gestao_siai_service.atualizar_pendencia(
        session,
        ator=usuario_atual,
        pendencia_id=pendencia_id,
        dados=dados,
    )
    return montar_pendencia_output(pendencia)


@router.get("/recuperacoes", response_model=PaginaResponse[RecuperacaoOutput])
def get_recuperacoes(
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    filial_id: Annotated[int | None, Query(gt=0)] = None,
    auditoria_id: Annotated[int | None, Query(gt=0)] = None,
) -> PaginaResponse[RecuperacaoOutput]:
    resultado = gestao_siai_service.listar_recuperacoes(
        session,
        ator=usuario_atual,
        filial_id=filial_id,
        auditoria_id=auditoria_id,
        page=page,
        size=size,
    )
    return PaginaResponse.from_resultado(
        resultado,
        [montar_recuperacao_output(r) for r in resultado.items],
    )


@router.post(
    "/auditorias/{auditoria_id}/recuperacoes",
    response_model=RecuperacaoOutput,
    status_code=status.HTTP_201_CREATED,
)
def post_recuperacao(
    auditoria_id: AuditoriaId,
    dados: RecuperacaoCreateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> RecuperacaoOutput:
    recuperacao = gestao_siai_service.criar_recuperacao(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        dados=dados,
    )
    return montar_recuperacao_output(recuperacao)


@router.delete(
    "/recuperacoes/{recuperacao_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_recuperacao(
    recuperacao_id: RecuperacaoId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> None:
    gestao_siai_service.remover_recuperacao(
        session,
        ator=usuario_atual,
        recuperacao_id=recuperacao_id,
    )
