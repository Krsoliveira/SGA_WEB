from typing import Annotated

from fastapi import APIRouter, Path, Query, Response, status

from app.api.authorization import GestorOrganizacionalDep
from app.api.deps import CurrentUserDep, DbSessionDep
from app.repositories.query_utils import DEFAULT_PAGE_SIZE
from app.schemas.common import PaginaResponse
from app.schemas.identidade import (
    CatalogoAtividadePadraoCreateRequest,
    CatalogoAtividadePadraoOutput,
    CatalogoAtividadePadraoUpdateRequest,
    CatalogoPesoHistoricoOutput,
    CatalogoVersaoHistoricoOutput,
    TipoNegocioCreateRequest,
    TipoNegocioOutput,
    TipoNegocioUpdateRequest,
)
from app.services.identidade_service import (
    atualizar_catalogo_atividade,
    atualizar_tipo_negocio,
    criar_catalogo_atividade,
    criar_tipo_negocio,
    desativar_catalogo_atividade,
    gerar_pdf_pta_catalogo,
    listar_catalogo_atividades,
    listar_historico_peso_catalogo,
    listar_tipos_negocio,
    listar_versoes_catalogo,
    obter_catalogo_atividade,
)

router = APIRouter(tags=["Identidade operacional (Fase 2)"])


@router.get("/tipos-negocio", response_model=PaginaResponse[TipoNegocioOutput])
def get_tipos_negocio(
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    busca: Annotated[str | None, Query(max_length=120)] = None,
    ativa: Annotated[bool | None, Query()] = None,
) -> PaginaResponse[TipoNegocioOutput]:
    resultado = listar_tipos_negocio(session, page=page, size=size, busca=busca, ativa=ativa)
    itens = [TipoNegocioOutput.model_validate(item) for item in resultado.items]
    return PaginaResponse.from_resultado(resultado, itens)


@router.post(
    "/tipos-negocio", response_model=TipoNegocioOutput, status_code=status.HTTP_201_CREATED
)
def post_tipo_negocio(
    dados: TipoNegocioCreateRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> TipoNegocioOutput:
    tipo = criar_tipo_negocio(session, ator=usuario_atual, dados=dados)
    return TipoNegocioOutput.model_validate(tipo)


@router.patch("/tipos-negocio/{tipo_id}", response_model=TipoNegocioOutput)
def patch_tipo_negocio(
    tipo_id: Annotated[int, Path(gt=0)],
    dados: TipoNegocioUpdateRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> TipoNegocioOutput:
    tipo = atualizar_tipo_negocio(session, ator=usuario_atual, tipo_id=tipo_id, dados=dados)
    return TipoNegocioOutput.model_validate(tipo)


@router.get(
    "/catalogo-atividades-padrao", response_model=PaginaResponse[CatalogoAtividadePadraoOutput]
)
def get_catalogo_atividades(
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    busca: Annotated[str | None, Query(max_length=120)] = None,
    tipo_negocio_id: Annotated[int | None, Query(gt=0)] = None,
    ativa: Annotated[bool | None, Query()] = None,
) -> PaginaResponse[CatalogoAtividadePadraoOutput]:
    resultado = listar_catalogo_atividades(
        session,
        page=page,
        size=size,
        busca=busca,
        tipo_negocio_id=tipo_negocio_id,
        ativa=ativa,
    )
    itens = [CatalogoAtividadePadraoOutput.model_validate(item) for item in resultado.items]
    return PaginaResponse.from_resultado(resultado, itens)


@router.get(
    "/catalogo-atividades-padrao/{catalogo_id}",
    response_model=CatalogoAtividadePadraoOutput,
)
def get_catalogo_atividade(
    catalogo_id: Annotated[int, Path(gt=0)],
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> CatalogoAtividadePadraoOutput:
    item = obter_catalogo_atividade(session, catalogo_id=catalogo_id)
    return CatalogoAtividadePadraoOutput.model_validate(item)


@router.post(
    "/catalogo-atividades-padrao",
    response_model=CatalogoAtividadePadraoOutput,
    status_code=status.HTTP_201_CREATED,
)
def post_catalogo_atividade(
    dados: CatalogoAtividadePadraoCreateRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> CatalogoAtividadePadraoOutput:
    item = criar_catalogo_atividade(session, ator=usuario_atual, dados=dados)
    return CatalogoAtividadePadraoOutput.model_validate(item)


@router.patch(
    "/catalogo-atividades-padrao/{catalogo_id}",
    response_model=CatalogoAtividadePadraoOutput,
)
def patch_catalogo_atividade(
    catalogo_id: Annotated[int, Path(gt=0)],
    dados: CatalogoAtividadePadraoUpdateRequest,
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> CatalogoAtividadePadraoOutput:
    item = atualizar_catalogo_atividade(
        session,
        ator=usuario_atual,
        catalogo_id=catalogo_id,
        dados=dados,
    )
    return CatalogoAtividadePadraoOutput.model_validate(item)


@router.delete(
    "/catalogo-atividades-padrao/{catalogo_id}",
    response_model=CatalogoAtividadePadraoOutput,
)
def delete_catalogo_atividade(
    catalogo_id: Annotated[int, Path(gt=0)],
    usuario_atual: GestorOrganizacionalDep,
    session: DbSessionDep,
) -> CatalogoAtividadePadraoOutput:
    item = desativar_catalogo_atividade(
        session,
        ator=usuario_atual,
        catalogo_id=catalogo_id,
    )
    return CatalogoAtividadePadraoOutput.model_validate(item)


@router.get(
    "/catalogo-atividades-padrao/{catalogo_id}/historico-peso",
    response_model=PaginaResponse[CatalogoPesoHistoricoOutput],
)
def get_historico_peso_catalogo(
    catalogo_id: Annotated[int, Path(gt=0)],
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
) -> PaginaResponse[CatalogoPesoHistoricoOutput]:
    resultado = listar_historico_peso_catalogo(
        session,
        catalogo_id=catalogo_id,
        page=page,
        size=size,
    )
    itens = [CatalogoPesoHistoricoOutput.model_validate(item) for item in resultado.items]
    return PaginaResponse.from_resultado(resultado, itens)


@router.get(
    "/catalogo-atividades-padrao/{catalogo_id}/versoes",
    response_model=PaginaResponse[CatalogoVersaoHistoricoOutput],
)
def get_versoes_catalogo(
    catalogo_id: Annotated[int, Path(gt=0)],
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
) -> PaginaResponse[CatalogoVersaoHistoricoOutput]:
    resultado = listar_versoes_catalogo(
        session,
        catalogo_id=catalogo_id,
        page=page,
        size=size,
    )
    itens = [CatalogoVersaoHistoricoOutput.model_validate(item) for item in resultado.items]
    return PaginaResponse.from_resultado(resultado, itens)


@router.get("/catalogo-atividades-padrao/{catalogo_id}/pta-pdf")
def get_pta_pdf_catalogo(
    catalogo_id: Annotated[int, Path(gt=0)],
    _usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> Response:
    pdf_bytes, nome_arquivo = gerar_pdf_pta_catalogo(session, catalogo_id=catalogo_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{nome_arquivo}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
