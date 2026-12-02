from typing import Annotated

from fastapi import APIRouter, File, Path, Query, UploadFile, status
from fastapi.responses import FileResponse, Response

from app.api.deps import CurrentUserDep, DbSessionDep, SettingsDep
from app.domain.enums import StatusAuditoria
from app.repositories.query_utils import DEFAULT_PAGE_SIZE
from app.schemas.auditorias import (
    AnexoOutput,
    AnotacaoRevisaoCreateRequest,
    AnotacaoRevisaoOutput,
    AnotacaoRevisaoResponderRequest,
    AprovarAuditoriaRequest,
    AtividadeCatalogoIncluirRequest,
    AtividadeCreateRequest,
    AtividadeUpdateRequest,
    AuditoriaCreateRequest,
    AuditoriaDetalheOutput,
    AuditoriaResumoOutput,
    AuditoriaUpdateRequest,
    ComparativoVisitaOutput,
    ConcluirAuditoriaRequest,
    DashboardResumoOutput,
    HistoricoVisitasAtividadeOutput,
    ItemComparativoVisitaOutput,
    PlanoAcaoUpdateRequest,
    RejeitarAuditoriaRequest,
    montar_anotacao_output,
    montar_detalhe,
    montar_resumo,
)
from app.schemas.common import PaginaResponse
from app.schemas.identidade import CatalogoAtividadePadraoOutput
from app.services import anexos_service, auditorias_service, pdf_service
from app.services.auditorias_service import (
    CampoOrdenacao,
    DirecaoOrdenacao,
    FiltrosAuditoria,
)

router = APIRouter(tags=["Auditorias"])

AuditoriaId = Annotated[int, Path(gt=0)]
AtividadeId = Annotated[int, Path(gt=0)]
AnexoId = Annotated[int, Path(gt=0)]
AnotacaoId = Annotated[int, Path(gt=0)]


@router.get("/dashboard/resumo", response_model=DashboardResumoOutput)
def get_resumo_dashboard(
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> DashboardResumoOutput:
    return auditorias_service.resumir_dashboard(session, ator=usuario_atual)


@router.get("/auditorias", response_model=PaginaResponse[AuditoriaResumoOutput])
def get_auditorias(
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    busca: Annotated[str | None, Query(max_length=60)] = None,
    status_filtro: Annotated[StatusAuditoria | None, Query(alias="status")] = None,
    filial_id: Annotated[int | None, Query(gt=0)] = None,
    categoria_id: Annotated[int | None, Query(gt=0)] = None,
    realizado_por_id: Annotated[int | None, Query(gt=0)] = None,
    ordenar_por: Annotated[CampoOrdenacao, Query()] = "criado_em",
    direcao: Annotated[DirecaoOrdenacao, Query()] = "desc",
) -> PaginaResponse[AuditoriaResumoOutput]:
    resultado = auditorias_service.listar_auditorias(
        session,
        ator=usuario_atual,
        filtros=FiltrosAuditoria(
            busca=busca,
            status=status_filtro,
            filial_id=filial_id,
            categoria_id=categoria_id,
            realizado_por_id=realizado_por_id,
            ordenar_por=ordenar_por,
            direcao=direcao,
        ),
        page=page,
        size=size,
    )
    return PaginaResponse.from_resultado(resultado, [montar_resumo(a) for a in resultado.items])


@router.post(
    "/auditorias",
    response_model=AuditoriaDetalheOutput,
    status_code=status.HTTP_201_CREATED,
)
def post_auditoria(
    dados: AuditoriaCreateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.criar_auditoria(session, ator=usuario_atual, dados=dados)
    return montar_detalhe(auditoria)


@router.get("/auditorias/{auditoria_id}", response_model=AuditoriaDetalheOutput)
def get_auditoria(
    auditoria_id: AuditoriaId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.obter_auditoria(
        session, ator=usuario_atual, auditoria_id=auditoria_id
    )
    return montar_detalhe(auditoria)


@router.get(
    "/auditorias/{auditoria_id}/comparativo-visita",
    response_model=ComparativoVisitaOutput,
)
def get_comparativo_visita(
    auditoria_id: AuditoriaId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> ComparativoVisitaOutput:
    auditoria, anterior, itens = auditorias_service.obter_comparativo_visita(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
    )
    return ComparativoVisitaOutput(
        auditoria_id=auditoria.id,
        filial_id=auditoria.filial_id,
        auditoria_anterior_id=anterior.id if anterior is not None else None,
        auditoria_anterior_codigo=anterior.codigo_relatorio if anterior is not None else None,
        itens=[
            ItemComparativoVisitaOutput(
                catalogo_uuid=item.catalogo_uuid,
                tipo=item.tipo,
                reincidencia=item.reincidencia,
                situacao_anterior=item.situacao_anterior,
                situacao_atual=item.situacao_atual,
                nao_realizada_nesta_visita=item.nao_realizada_nesta_visita,
            )
            for item in itens
        ],
    )


@router.put("/auditorias/{auditoria_id}/plano-acao", response_model=AuditoriaDetalheOutput)
def put_plano_acao(
    auditoria_id: AuditoriaId,
    dados: PlanoAcaoUpdateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.atualizar_plano_acao(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        dados=dados,
    )
    return montar_detalhe(auditoria)


@router.patch("/auditorias/{auditoria_id}", response_model=AuditoriaDetalheOutput)
def patch_auditoria(
    auditoria_id: AuditoriaId,
    dados: AuditoriaUpdateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.atualizar_auditoria(
        session, ator=usuario_atual, auditoria_id=auditoria_id, dados=dados
    )
    return montar_detalhe(auditoria)


@router.post("/auditorias/{auditoria_id}/submeter", response_model=AuditoriaDetalheOutput)
def post_submeter_auditoria(
    auditoria_id: AuditoriaId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.submeter_auditoria(
        session, ator=usuario_atual, auditoria_id=auditoria_id
    )
    return montar_detalhe(auditoria)


@router.post("/auditorias/{auditoria_id}/aprovar", response_model=AuditoriaDetalheOutput)
def post_aprovar_auditoria(
    auditoria_id: AuditoriaId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    dados: AprovarAuditoriaRequest | None = None,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.aprovar_auditoria(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        dados=dados or AprovarAuditoriaRequest(),
    )
    return montar_detalhe(auditoria)


@router.post("/auditorias/{auditoria_id}/rejeitar", response_model=AuditoriaDetalheOutput)
def post_rejeitar_auditoria(
    auditoria_id: AuditoriaId,
    dados: RejeitarAuditoriaRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.rejeitar_auditoria(
        session, ator=usuario_atual, auditoria_id=auditoria_id, dados=dados
    )
    return montar_detalhe(auditoria)


@router.post("/auditorias/{auditoria_id}/concluir", response_model=AuditoriaDetalheOutput)
def post_concluir_auditoria(
    auditoria_id: AuditoriaId,
    dados: ConcluirAuditoriaRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.concluir_auditoria(
        session, ator=usuario_atual, auditoria_id=auditoria_id, dados=dados
    )
    return montar_detalhe(auditoria)


@router.get(
    "/auditorias/{auditoria_id}/catalogo-nao-vinculado",
    response_model=list[CatalogoAtividadePadraoOutput],
)
def get_catalogo_nao_vinculado(
    auditoria_id: AuditoriaId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> list[CatalogoAtividadePadraoOutput]:
    itens = auditorias_service.listar_catalogo_nao_vinculado_a_filial(
        session, ator=usuario_atual, auditoria_id=auditoria_id
    )
    return [CatalogoAtividadePadraoOutput.model_validate(item) for item in itens]


@router.post(
    "/auditorias/{auditoria_id}/atividades/catalogo",
    response_model=AuditoriaDetalheOutput,
    status_code=status.HTTP_201_CREATED,
)
def post_atividade_catalogo(
    auditoria_id: AuditoriaId,
    dados: AtividadeCatalogoIncluirRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.incluir_atividade_do_catalogo(
        session, ator=usuario_atual, auditoria_id=auditoria_id, dados=dados
    )
    return montar_detalhe(auditoria)


@router.post(
    "/auditorias/{auditoria_id}/atividades",
    response_model=AuditoriaDetalheOutput,
    status_code=status.HTTP_201_CREATED,
)
def post_atividade(
    auditoria_id: AuditoriaId,
    dados: AtividadeCreateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.criar_atividade(
        session, ator=usuario_atual, auditoria_id=auditoria_id, dados=dados
    )
    return montar_detalhe(auditoria)


@router.get(
    "/auditorias/{auditoria_id}/atividades/{atividade_id}/historico-visitas",
    response_model=HistoricoVisitasAtividadeOutput,
)
def get_historico_visitas_atividade(
    auditoria_id: AuditoriaId,
    atividade_id: AtividadeId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> HistoricoVisitasAtividadeOutput:
    return auditorias_service.obter_historico_visitas_atividade(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        atividade_id=atividade_id,
    )


@router.patch(
    "/auditorias/{auditoria_id}/atividades/{atividade_id}",
    response_model=AuditoriaDetalheOutput,
)
def patch_atividade(
    auditoria_id: AuditoriaId,
    atividade_id: AtividadeId,
    dados: AtividadeUpdateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AuditoriaDetalheOutput:
    auditoria = auditorias_service.atualizar_atividade(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        atividade_id=atividade_id,
        dados=dados,
    )
    return montar_detalhe(auditoria)


@router.delete(
    "/auditorias/{auditoria_id}/atividades/{atividade_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_atividade(
    auditoria_id: AuditoriaId,
    atividade_id: AtividadeId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> None:
    auditorias_service.remover_atividade(
        session, ator=usuario_atual, auditoria_id=auditoria_id, atividade_id=atividade_id
    )


@router.get(
    "/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes",
    response_model=PaginaResponse[AnotacaoRevisaoOutput],
)
def get_anotacoes_atividade(
    auditoria_id: AuditoriaId,
    atividade_id: AtividadeId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
) -> PaginaResponse[AnotacaoRevisaoOutput]:
    resultado = auditorias_service.listar_anotacoes_atividade(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        atividade_id=atividade_id,
        page=page,
        size=size,
    )
    return PaginaResponse.from_resultado(
        resultado,
        [montar_anotacao_output(anot) for anot in resultado.items],
    )


@router.post(
    "/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes",
    response_model=AnotacaoRevisaoOutput,
    status_code=status.HTTP_201_CREATED,
)
def post_anotacao_atividade(
    auditoria_id: AuditoriaId,
    atividade_id: AtividadeId,
    dados: AnotacaoRevisaoCreateRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AnotacaoRevisaoOutput:
    anotacao = auditorias_service.criar_anotacao_revisao(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        atividade_id=atividade_id,
        dados=dados,
    )
    return montar_anotacao_output(anotacao)


@router.patch(
    "/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/responder",
    response_model=AnotacaoRevisaoOutput,
)
def patch_responder_anotacao_atividade(
    auditoria_id: AuditoriaId,
    atividade_id: AtividadeId,
    anotacao_id: AnotacaoId,
    dados: AnotacaoRevisaoResponderRequest,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AnotacaoRevisaoOutput:
    anotacao = auditorias_service.responder_anotacao_revisao(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        atividade_id=atividade_id,
        anotacao_id=anotacao_id,
        dados=dados,
    )
    return montar_anotacao_output(anotacao)


@router.post(
    "/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/sanar",
    response_model=AnotacaoRevisaoOutput,
)
def post_sanar_anotacao_atividade(
    auditoria_id: AuditoriaId,
    atividade_id: AtividadeId,
    anotacao_id: AnotacaoId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AnotacaoRevisaoOutput:
    anotacao = auditorias_service.sanar_anotacao_revisao(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        atividade_id=atividade_id,
        anotacao_id=anotacao_id,
    )
    return montar_anotacao_output(anotacao)


@router.post(
    "/auditorias/{auditoria_id}/atividades/{atividade_id}/anotacoes/{anotacao_id}/marcar-lida",
    response_model=AnotacaoRevisaoOutput,
)
def post_marcar_anotacao_lida(
    auditoria_id: AuditoriaId,
    atividade_id: AtividadeId,
    anotacao_id: AnotacaoId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> AnotacaoRevisaoOutput:
    anotacao = auditorias_service.marcar_anotacao_lida(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        atividade_id=atividade_id,
        anotacao_id=anotacao_id,
    )
    return montar_anotacao_output(anotacao)


@router.post(
    "/auditorias/{auditoria_id}/anexos",
    response_model=AnexoOutput,
    status_code=status.HTTP_201_CREATED,
)
def post_anexo(
    auditoria_id: AuditoriaId,
    arquivo: Annotated[UploadFile, File()],
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    settings: SettingsDep,
) -> AnexoOutput:
    anexo = anexos_service.salvar_anexo(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        upload=arquivo,
        settings=settings,
    )
    return AnexoOutput.model_validate(anexo)


@router.get("/auditorias/{auditoria_id}/anexos/{anexo_id}/download", response_class=FileResponse)
def get_download_anexo(
    auditoria_id: AuditoriaId,
    anexo_id: AnexoId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    settings: SettingsDep,
) -> FileResponse:
    anexo, caminho = anexos_service.obter_anexo_para_download(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        anexo_id=anexo_id,
        settings=settings,
    )
    return FileResponse(
        caminho,
        media_type=anexo.content_type,
        filename=anexo.nome_original,
        content_disposition_type="attachment",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.delete(
    "/auditorias/{auditoria_id}/anexos/{anexo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_anexo(
    auditoria_id: AuditoriaId,
    anexo_id: AnexoId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
    settings: SettingsDep,
) -> None:
    anexos_service.remover_anexo(
        session,
        ator=usuario_atual,
        auditoria_id=auditoria_id,
        anexo_id=anexo_id,
        settings=settings,
    )


@router.get("/auditorias/{auditoria_id}/pdf", response_class=Response)
def get_pdf_auditoria(
    auditoria_id: AuditoriaId,
    usuario_atual: CurrentUserDep,
    session: DbSessionDep,
) -> Response:
    conteudo, nome_arquivo = pdf_service.emitir_pdf_auditoria(
        session, ator=usuario_atual, auditoria_id=auditoria_id
    )
    return Response(
        content=conteudo,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{nome_arquivo}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
