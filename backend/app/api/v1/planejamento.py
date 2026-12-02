from typing import Annotated

from fastapi import APIRouter, Path, Query, status

from app.api.authorization import GestorOrganizacionalDep
from app.api.deps import CurrentUserDep, DbSessionDep
from app.domain.enums import SituacaoCronograma
from app.repositories.query_utils import DEFAULT_PAGE_SIZE
from app.schemas.common import PaginaResponse
from app.schemas.planejamento import (
    ANO_MAXIMO_PLANEJAMENTO,
    ANO_MINIMO_PLANEJAMENTO,
    CronogramaCreateRequest,
    CronogramaUpdateRequest,
    CronogramaVisitaOutput,
    LinhaPlanejamentoAnualOutput,
    MatrizPlanejamentoAnualOutput,
    PlanejamentoUpsertRequest,
    montar_cronograma_output,
)
from app.services import planejamento_service

router = APIRouter(tags=["Planejamento Anual e Cronograma"])

AnoPath = Annotated[int, Path(ge=ANO_MINIMO_PLANEJAMENTO, le=ANO_MAXIMO_PLANEJAMENTO)]
FilialIdPath = Annotated[int, Path(gt=0)]
VisitaIdPath = Annotated[int, Path(gt=0)]


@router.get("/planejamento-anual", response_model=MatrizPlanejamentoAnualOutput)
def get_planejamento_anual(
    ano: Annotated[int, Query(ge=ANO_MINIMO_PLANEJAMENTO, le=ANO_MAXIMO_PLANEJAMENTO)],
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> MatrizPlanejamentoAnualOutput:
    return planejamento_service.obter_matriz_planejamento_anual(session, ano=ano)


@router.put(
    "/planejamento-anual/{ano}/filiais/{filial_id}",
    response_model=LinhaPlanejamentoAnualOutput,
)
def put_planejamento_anual_filial(
    ano: AnoPath,
    filial_id: FilialIdPath,
    dados: PlanejamentoUpsertRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> LinhaPlanejamentoAnualOutput:
    return planejamento_service.salvar_meta_planejamento_anual(
        session,
        ator=usuario_atual,
        ano=ano,
        filial_id=filial_id,
        dados=dados,
    )


@router.get("/cronograma", response_model=PaginaResponse[CronogramaVisitaOutput])
def get_cronograma(
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    ano: Annotated[
        int | None, Query(ge=ANO_MINIMO_PLANEJAMENTO, le=ANO_MAXIMO_PLANEJAMENTO)
    ] = None,
    trimestre: Annotated[int | None, Query(ge=1, le=4)] = None,
    filial_id: Annotated[int | None, Query(gt=0)] = None,
    situacao: Annotated[SituacaoCronograma | None, Query()] = None,
) -> PaginaResponse[CronogramaVisitaOutput]:
    resultado = planejamento_service.listar_cronograma(
        session,
        ano=ano,
        trimestre=trimestre,
        filial_id=filial_id,
        situacao=situacao,
        page=page,
        size=size,
    )
    return PaginaResponse.from_resultado(
        resultado,
        [montar_cronograma_output(v) for v in resultado.items],
    )


@router.post(
    "/cronograma",
    response_model=CronogramaVisitaOutput,
    status_code=status.HTTP_201_CREATED,
)
def post_cronograma(
    dados: CronogramaCreateRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> CronogramaVisitaOutput:
    visita = planejamento_service.criar_visita_cronograma(
        session,
        ator=usuario_atual,
        dados=dados,
    )
    return montar_cronograma_output(visita)


@router.patch("/cronograma/{visita_id}", response_model=CronogramaVisitaOutput)
def patch_cronograma(
    visita_id: VisitaIdPath,
    dados: CronogramaUpdateRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> CronogramaVisitaOutput:
    visita = planejamento_service.atualizar_visita_cronograma(
        session,
        ator=usuario_atual,
        visita_id=visita_id,
        dados=dados,
    )
    return montar_cronograma_output(visita)


@router.delete(
    "/cronograma/{visita_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_cronograma(
    visita_id: VisitaIdPath,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> None:
    planejamento_service.remover_visita_cronograma(
        session,
        ator=usuario_atual,
        visita_id=visita_id,
    )
