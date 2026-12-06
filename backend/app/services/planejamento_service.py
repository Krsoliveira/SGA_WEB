from collections import Counter

from sqlalchemy.orm import Session

from app.core.errors import (
    ConflitoDeEstadoError,
    RecursoNaoEncontradoError,
    RegraDeNegocioError,
)
from app.domain.calendario import (
    calcular_dias_uteis,
    calcular_percentual_execucao,
    trimestre_da_data,
)
from app.domain.enums import SituacaoCronograma, StatusAuditoria
from app.domain.policies import exigir_alcance_sobre_auditoria
from app.models.base import utc_now
from app.models.entities import CronogramaVisita, Filial, PlanejamentoAnualUnidade, Usuario
from app.repositories.cadastros_repo import buscar_filial_por_id
from app.repositories.planejamento_repo import (
    buscar_auditoria_por_id,
    buscar_meta_por_ano_e_filial,
    buscar_visita_cronograma_por_id,
    listar_auditorias_realizadas_no_ano,
    listar_cronograma_paginado,
    listar_filiais_ativas_por_codigo,
    listar_metas_por_ano,
)
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.repositories.usuarios_repo import buscar_usuario_por_id
from app.schemas.planejamento import (
    ANO_MAXIMO_PLANEJAMENTO,
    ANO_MINIMO_PLANEJAMENTO,
    CronogramaCreateRequest,
    CronogramaUpdateRequest,
    LinhaPlanejamentoAnualOutput,
    MatrizPlanejamentoAnualOutput,
    PlanejamentoUpsertRequest,
)
from app.services.auditorias.alcance import equipe_do_ator


def _montar_linha_planejamento(
    *,
    filial: Filial,
    ano: int,
    meta: PlanejamentoAnualUnidade | None,
    realizados: Counter[tuple[int, int]],
) -> LinhaPlanejamentoAnualOutput:
    t1_plan = meta.t1_planejado if meta is not None else 0
    t2_plan = meta.t2_planejado if meta is not None else 0
    t3_plan = meta.t3_planejado if meta is not None else 0
    t4_plan = meta.t4_planejado if meta is not None else 0

    t1_real = realizados[(filial.id, 1)]
    t2_real = realizados[(filial.id, 2)]
    t3_real = realizados[(filial.id, 3)]
    t4_real = realizados[(filial.id, 4)]

    total_plan = t1_plan + t2_plan + t3_plan + t4_plan
    total_real = t1_real + t2_real + t3_real + t4_real

    return LinhaPlanejamentoAnualOutput(
        filial_id=filial.id,
        filial_codigo=filial.codigo,
        filial_nome=filial.nome,
        filial_uf=filial.uf,
        ano=ano,
        t1_planejado=t1_plan,
        t1_realizado=t1_real,
        t2_planejado=t2_plan,
        t2_realizado=t2_real,
        t3_planejado=t3_plan,
        t3_realizado=t3_real,
        t4_planejado=t4_plan,
        t4_realizado=t4_real,
        total_planejado=total_plan,
        total_realizado=total_real,
        percentual_execucao=calcular_percentual_execucao(total_plan, total_real),
        observacao=meta.observacao if meta is not None else None,
    )


def _validar_auditor_lider(session: Session, auditor_lider_id: int | None) -> None:
    if auditor_lider_id is None:
        return
    auditor = buscar_usuario_por_id(session, auditor_lider_id)
    if auditor is None or not auditor.ativo:
        raise RegraDeNegocioError("O auditor líder informado não existe ou está inativo.")


def _validar_auditoria_da_filial(
    session: Session,
    *,
    ator: Usuario,
    filial_id: int,
    auditoria_id: int | None,
) -> None:
    if auditoria_id is None:
        return
    auditoria = buscar_auditoria_por_id(session, auditoria_id)
    if auditoria is None:
        raise RegraDeNegocioError("A auditoria informada não pertence à filial da visita.")
    exigir_alcance_sobre_auditoria(
        usuario_id=ator.id,
        usuario_role=ator.role,
        equipe_ids=equipe_do_ator(session, ator),
        realizado_por_id=auditoria.realizado_por_id,
    )
    if auditoria.filial_id != filial_id:
        raise RegraDeNegocioError("A auditoria informada não pertence à filial da visita.")


def _recarregar_visita(session: Session, visita_id: int) -> CronogramaVisita:
    visita = buscar_visita_cronograma_por_id(session, visita_id)
    if visita is None:  # pragma: no cover - linha acabou de ser persistida
        raise RecursoNaoEncontradoError("Visita do cronograma não encontrada.")
    return visita


def obter_matriz_planejamento_anual(
    session: Session,
    *,
    ano: int,
) -> MatrizPlanejamentoAnualOutput:
    filiais = listar_filiais_ativas_por_codigo(session)
    metas_por_filial = {meta.filial_id: meta for meta in listar_metas_por_ano(session, ano)}
    realizados: Counter[tuple[int, int]] = Counter(
        (filial_id, trimestre_da_data(data_inicio))
        for filial_id, data_inicio in listar_auditorias_realizadas_no_ano(session, ano=ano)
    )

    itens = [
        _montar_linha_planejamento(
            filial=filial,
            ano=ano,
            meta=metas_por_filial.get(filial.id),
            realizados=realizados,
        )
        for filial in filiais
    ]
    total_planejado = sum(item.total_planejado for item in itens)
    total_realizado = sum(item.total_realizado for item in itens)

    return MatrizPlanejamentoAnualOutput(
        ano=ano,
        total_planejado=total_planejado,
        total_realizado=total_realizado,
        percentual_execucao=calcular_percentual_execucao(total_planejado, total_realizado),
        itens=itens,
    )


def salvar_meta_planejamento_anual(
    session: Session,
    *,
    ator: Usuario,
    ano: int,
    filial_id: int,
    dados: PlanejamentoUpsertRequest,
) -> LinhaPlanejamentoAnualOutput:
    filial = buscar_filial_por_id(session, filial_id)
    if filial is None:
        raise RecursoNaoEncontradoError("Filial não encontrada.")

    agora = utc_now()
    meta = buscar_meta_por_ano_e_filial(session, ano=ano, filial_id=filial_id)
    if meta is None:
        meta = PlanejamentoAnualUnidade(
            ano=ano,
            filial_id=filial_id,
            t1_planejado=dados.t1_planejado,
            t2_planejado=dados.t2_planejado,
            t3_planejado=dados.t3_planejado,
            t4_planejado=dados.t4_planejado,
            observacao=dados.observacao,
            atualizado_por_id=ator.id,
            criado_em=agora,
            atualizado_em=agora,
        )
        session.add(meta)
    else:
        meta.t1_planejado = dados.t1_planejado
        meta.t2_planejado = dados.t2_planejado
        meta.t3_planejado = dados.t3_planejado
        meta.t4_planejado = dados.t4_planejado
        meta.observacao = dados.observacao
        meta.atualizado_por_id = ator.id
        meta.atualizado_em = agora

    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="PlanejamentoAnualUnidade",
        entidade_id=meta.id,
        acao="SALVAR_META_PLANEJAMENTO",
        ator_id=ator.id,
        detalhes={
            "ano": ano,
            "filial_id": filial_id,
            "t1_planejado": meta.t1_planejado,
            "t2_planejado": meta.t2_planejado,
            "t3_planejado": meta.t3_planejado,
            "t4_planejado": meta.t4_planejado,
        },
    )
    session.commit()

    realizados: Counter[tuple[int, int]] = Counter(
        (fid, trimestre_da_data(data_inicio))
        for fid, data_inicio in listar_auditorias_realizadas_no_ano(
            session,
            ano=ano,
            filial_id=filial_id,
        )
    )
    return _montar_linha_planejamento(
        filial=filial,
        ano=ano,
        meta=meta,
        realizados=realizados,
    )


def listar_cronograma(
    session: Session,
    *,
    ano: int | None = None,
    trimestre: int | None = None,
    filial_id: int | None = None,
    situacao: SituacaoCronograma | None = None,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[CronogramaVisita]:
    return listar_cronograma_paginado(
        session,
        ano=ano,
        trimestre=trimestre,
        filial_id=filial_id,
        situacao=situacao,
        page=page,
        size=size,
    )


def criar_visita_cronograma(
    session: Session,
    *,
    ator: Usuario,
    dados: CronogramaCreateRequest,
) -> CronogramaVisita:
    filial = buscar_filial_por_id(session, dados.filial_id)
    if filial is None:
        raise RecursoNaoEncontradoError("Filial não encontrada.")
    _validar_auditor_lider(session, dados.auditor_lider_id)
    _validar_auditoria_da_filial(
        session,
        ator=ator,
        filial_id=dados.filial_id,
        auditoria_id=dados.auditoria_id,
    )

    dias_previstos = (
        dados.dias_uteis_previstos
        if dados.dias_uteis_previstos is not None
        else max(1, calcular_dias_uteis(dados.data_inicio_prevista, dados.data_fim_prevista))
    )
    agora = utc_now()
    visita = CronogramaVisita(
        ano=dados.data_inicio_prevista.year,
        trimestre=trimestre_da_data(dados.data_inicio_prevista),
        filial_id=dados.filial_id,
        auditor_lider_id=dados.auditor_lider_id,
        auditoria_id=dados.auditoria_id,
        data_inicio_prevista=dados.data_inicio_prevista,
        data_fim_prevista=dados.data_fim_prevista,
        dias_uteis_previstos=dias_previstos,
        situacao=SituacaoCronograma.PLANEJADA,
        observacao=dados.observacao,
        criado_por_id=ator.id,
        criado_em=agora,
        atualizado_em=agora,
    )
    session.add(visita)
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="CronogramaVisita",
        entidade_id=visita.id,
        acao="CRIAR_VISITA_CRONOGRAMA",
        ator_id=ator.id,
        detalhes={
            "ano": visita.ano,
            "trimestre": visita.trimestre,
            "filial_id": visita.filial_id,
            "dias_uteis_previstos": visita.dias_uteis_previstos,
        },
    )
    session.commit()
    return _recarregar_visita(session, visita.id)


def atualizar_visita_cronograma(
    session: Session,
    *,
    ator: Usuario,
    visita_id: int,
    dados: CronogramaUpdateRequest,
) -> CronogramaVisita:
    visita = buscar_visita_cronograma_por_id(session, visita_id)
    if visita is None:
        raise RecursoNaoEncontradoError("Visita do cronograma não encontrada.")

    campos = dados.model_fields_set

    inicio_prev = (
        dados.data_inicio_prevista
        if "data_inicio_prevista" in campos and dados.data_inicio_prevista is not None
        else visita.data_inicio_prevista
    )
    fim_prev = (
        dados.data_fim_prevista
        if "data_fim_prevista" in campos and dados.data_fim_prevista is not None
        else visita.data_fim_prevista
    )
    if fim_prev < inicio_prev:
        raise RegraDeNegocioError(
            "A data final prevista deve ser maior ou igual à data inicial prevista."
        )
    if not (ANO_MINIMO_PLANEJAMENTO <= inicio_prev.year <= ANO_MAXIMO_PLANEJAMENTO):
        raise RegraDeNegocioError(
            f"O ano da data inicial prevista deve estar entre "
            f"{ANO_MINIMO_PLANEJAMENTO} e {ANO_MAXIMO_PLANEJAMENTO}."
        )

    inicio_real = (
        dados.data_inicio_realizada
        if "data_inicio_realizada" in campos
        else visita.data_inicio_realizada
    )
    fim_real = (
        dados.data_fim_realizada if "data_fim_realizada" in campos else visita.data_fim_realizada
    )
    if inicio_real is not None and fim_real is not None and fim_real < inicio_real:
        raise RegraDeNegocioError(
            "A data final realizada deve ser maior ou igual à data inicial realizada."
        )

    if "auditor_lider_id" in campos:
        _validar_auditor_lider(session, dados.auditor_lider_id)
    if "auditoria_id" in campos:
        _validar_auditoria_da_filial(
            session,
            ator=ator,
            filial_id=visita.filial_id,
            auditoria_id=dados.auditoria_id,
        )

    # Todas as validações passaram: aplica mutações no agregado
    datas_prev_alteradas = "data_inicio_prevista" in campos or "data_fim_prevista" in campos
    if datas_prev_alteradas:
        visita.data_inicio_prevista = inicio_prev
        visita.data_fim_prevista = fim_prev
        visita.ano = inicio_prev.year
        visita.trimestre = trimestre_da_data(inicio_prev)

    if "dias_uteis_previstos" in campos and dados.dias_uteis_previstos is not None:
        visita.dias_uteis_previstos = dados.dias_uteis_previstos
    elif datas_prev_alteradas:
        visita.dias_uteis_previstos = max(1, calcular_dias_uteis(inicio_prev, fim_prev))

    if "data_inicio_realizada" in campos:
        visita.data_inicio_realizada = dados.data_inicio_realizada
    if "data_fim_realizada" in campos:
        visita.data_fim_realizada = dados.data_fim_realizada

    if "dias_uteis_realizados" in campos:
        visita.dias_uteis_realizados = dados.dias_uteis_realizados
    elif (
        inicio_real is not None
        and fim_real is not None
        and (
            visita.dias_uteis_realizados is None
            or "data_inicio_realizada" in campos
            or "data_fim_realizada" in campos
        )
    ):
        visita.dias_uteis_realizados = max(1, calcular_dias_uteis(inicio_real, fim_real))

    if "auditor_lider_id" in campos:
        visita.auditor_lider_id = dados.auditor_lider_id
    if "auditoria_id" in campos:
        visita.auditoria_id = dados.auditoria_id
    if "situacao" in campos and dados.situacao is not None:
        visita.situacao = dados.situacao
    if "observacao" in campos:
        visita.observacao = dados.observacao

    visita.atualizado_em = utc_now()
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="CronogramaVisita",
        entidade_id=visita.id,
        acao="ATUALIZAR_VISITA_CRONOGRAMA",
        ator_id=ator.id,
        detalhes={
            "campos_alterados": sorted(campos),
            "situacao": str(visita.situacao),
        },
    )
    session.commit()
    return _recarregar_visita(session, visita.id)


def remover_visita_cronograma(
    session: Session,
    *,
    ator: Usuario,
    visita_id: int,
) -> None:
    visita = buscar_visita_cronograma_por_id(session, visita_id)
    if visita is None:
        raise RecursoNaoEncontradoError("Visita do cronograma não encontrada.")
    if visita.auditoria is not None and visita.auditoria.status == StatusAuditoria.CONCLUIDO:
        raise ConflitoDeEstadoError(
            "Não é possível remover visita vinculada a uma auditoria concluída."
        )

    filial_id = visita.filial_id
    ano = visita.ano
    session.delete(visita)
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="CronogramaVisita",
        entidade_id=visita_id,
        acao="REMOVER_VISITA_CRONOGRAMA",
        ator_id=ator.id,
        detalhes={"ano": ano, "filial_id": filial_id},
    )
    session.commit()
