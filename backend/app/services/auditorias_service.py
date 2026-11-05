from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import RecursoNaoEncontradoError, RegraDeNegocioError
from app.domain.enums import Role, SituacaoAtividade, StatusAuditoria
from app.domain.policies import (
    exigir_alcance_sobre_auditoria,
    exigir_auditoria_em_elaboracao,
    validar_campos_situacao_atividade,
    validar_transicao_aprovacao,
    validar_transicao_conclusao,
    validar_transicao_rejeicao,
    validar_transicao_submissao,
)
from app.models.base import utc_now
from app.models.entities import POP, AtividadeAuditoria, Auditoria, Usuario
from app.repositories.auditorias_repo import (
    FiltrosAuditoria,
    buscar_atividade,
    buscar_auditoria_completa,
    contar_auditorias_por_status,
    listar_auditorias_paginadas,
    listar_pops_publicados_com_passos,
    reservar_proximo_numero,
)
from app.repositories.cadastros_repo import buscar_categoria_por_id, buscar_filial_por_id
from app.repositories.query_utils import DEFAULT_PAGE_SIZE, PaginaResultado
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.repositories.usuarios_repo import buscar_usuario_por_id, listar_ids_equipe_do_gerente
from app.schemas.auditorias import (
    AprovarAuditoriaRequest,
    AtividadeCreateRequest,
    AtividadeUpdateRequest,
    AuditoriaCreateRequest,
    AuditoriaUpdateRequest,
    ConcluirAuditoriaRequest,
    DashboardResumoOutput,
    RejeitarAuditoriaRequest,
)

FORMATO_CODIGO_RELATORIO = "{ano}.{sequencial:04d}"


def _equipe_do_ator(session: Session, ator: Usuario) -> set[int]:
    if ator.role != Role.MANAGER:
        return set()
    return listar_ids_equipe_do_gerente(session, ator.id)


def carregar_auditoria_no_alcance(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
) -> tuple[Auditoria, set[int]]:
    """Carrega o relatório e confere o alcance do ator antes de qualquer outra regra."""
    auditoria = buscar_auditoria_completa(session, auditoria_id)
    if auditoria is None:
        raise RecursoNaoEncontradoError("Relatório de auditoria não encontrado.")
    equipe_ids = _equipe_do_ator(session, ator)
    exigir_alcance_sobre_auditoria(
        usuario_id=ator.id,
        usuario_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
    )
    return auditoria, equipe_ids


def _montar_atividade_a_partir_do_pop(pop: POP) -> AtividadeAuditoria:
    procedimento = "\n".join(passo.conteudo for passo in pop.passos)
    return AtividadeAuditoria(
        pop_origem_id=pop.id,
        atividade_desc=pop.titulo[:300],
        testes_realizados=procedimento or None,
        situacao=SituacaoAtividade.PENDENTE,
    )


def listar_auditorias(
    session: Session,
    *,
    ator: Usuario,
    filtros: FiltrosAuditoria,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[Auditoria]:
    return listar_auditorias_paginadas(
        session,
        usuario_id=ator.id,
        role=ator.role,
        equipe_ids=_equipe_do_ator(session, ator),
        filtros=filtros,
        page=page,
        size=size,
    )


def resumir_dashboard(session: Session, *, ator: Usuario) -> DashboardResumoOutput:
    contagens = contar_auditorias_por_status(
        session,
        usuario_id=ator.id,
        role=ator.role,
        equipe_ids=_equipe_do_ator(session, ator),
    )
    return DashboardResumoOutput(
        total=sum(contagens.values()),
        em_elaboracao=contagens.get(StatusAuditoria.EM_ELABORACAO, 0),
        pendente_revisao=contagens.get(StatusAuditoria.PENDENTE_REVISAO, 0),
        aprovado=contagens.get(StatusAuditoria.APROVADO, 0),
        concluido=contagens.get(StatusAuditoria.CONCLUIDO, 0),
    )


def obter_auditoria(session: Session, *, ator: Usuario, auditoria_id: int) -> Auditoria:
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    return auditoria


def criar_auditoria(
    session: Session,
    *,
    ator: Usuario,
    dados: AuditoriaCreateRequest,
) -> Auditoria:
    responsavel_id = dados.realizado_por_id or ator.id
    exigir_alcance_sobre_auditoria(
        usuario_id=ator.id,
        usuario_role=ator.role,
        equipe_ids=_equipe_do_ator(session, ator),
        realizado_por_id=responsavel_id,
    )

    categoria = buscar_categoria_por_id(session, dados.categoria_id)
    if categoria is None:
        raise RecursoNaoEncontradoError("Categoria informada não encontrada.")
    if not categoria.ativa:
        raise RegraDeNegocioError("A categoria selecionada encontra-se inativa.")

    filial = buscar_filial_por_id(session, dados.filial_id)
    if filial is None:
        raise RecursoNaoEncontradoError("Filial informada não encontrada.")
    if not filial.ativa:
        raise RegraDeNegocioError("A filial selecionada encontra-se inativa.")

    responsavel = buscar_usuario_por_id(session, responsavel_id)
    if responsavel is None:
        raise RecursoNaoEncontradoError("Auditor responsável não encontrado.")
    if not responsavel.ativo:
        raise RegraDeNegocioError("O auditor responsável encontra-se inativo.")

    # Número gravado a partir do instante UTC do servidor; nunca recalculado na leitura.
    instante = utc_now()
    sequencial = reservar_proximo_numero(session, instante.year)
    atividades = [
        _montar_atividade_a_partir_do_pop(pop)
        for pop in listar_pops_publicados_com_passos(session, categoria.id)
    ]

    auditoria = Auditoria(
        codigo_relatorio=FORMATO_CODIGO_RELATORIO.format(ano=instante.year, sequencial=sequencial),
        ano_exercicio=instante.year,
        numero_sequencial=sequencial,
        data_inicio=dados.data_inicio,
        status=StatusAuditoria.EM_ELABORACAO,
        categoria_id=categoria.id,
        filial_id=filial.id,
        realizado_por_id=responsavel.id,
        criado_em=instante,
        atualizado_em=instante,
        atividades=atividades,
    )
    session.add(auditoria)
    session.flush()

    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="CRIAR_AUDITORIA",
        ator_id=ator.id,
        detalhes={
            "codigo_relatorio": auditoria.codigo_relatorio,
            "total_atividades": len(atividades),
        },
    )
    session.commit()
    return _recarregar(session, auditoria.id)


def _recarregar(session: Session, auditoria_id: int) -> Auditoria:
    auditoria = buscar_auditoria_completa(session, auditoria_id)
    if auditoria is None:  # pragma: no cover - a linha acabou de ser gravada
        raise RecursoNaoEncontradoError("Relatório de auditoria não encontrado.")
    session.refresh(auditoria)
    return auditoria


def atualizar_auditoria(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: AuditoriaUpdateRequest,
) -> Auditoria:
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)

    campos = dados.model_fields_set
    novo_inicio = dados.data_inicio if "data_inicio" in campos else auditoria.data_inicio
    novo_fim = dados.data_final if "data_final" in campos else auditoria.data_final
    if novo_inicio is None:
        raise RegraDeNegocioError("A data de início é obrigatória.")
    if novo_fim is not None and novo_fim < novo_inicio:
        raise RegraDeNegocioError("A data final não pode ser anterior à data de início.")

    auditoria.data_inicio = novo_inicio
    auditoria.data_final = novo_fim
    auditoria.atualizado_em = utc_now()
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="ATUALIZAR_AUDITORIA",
        ator_id=ator.id,
        detalhes={"campos_alterados": sorted(campos)},
    )
    session.commit()
    return _recarregar(session, auditoria.id)


def submeter_auditoria(session: Session, *, ator: Usuario, auditoria_id: int) -> Auditoria:
    auditoria, equipe_ids = carregar_auditoria_no_alcance(
        session, ator=ator, auditoria_id=auditoria_id
    )
    validar_transicao_submissao(
        status_atual=auditoria.status,
        usuario_id=ator.id,
        usuario_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
        situacoes_atividades=[a.situacao for a in auditoria.atividades],
    )
    auditoria.status = StatusAuditoria.PENDENTE_REVISAO
    auditoria.atualizado_em = utc_now()
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="SUBMETER_AUDITORIA",
        ator_id=ator.id,
    )
    session.commit()
    return _recarregar(session, auditoria.id)


def aprovar_auditoria(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: AprovarAuditoriaRequest,
) -> Auditoria:
    auditoria, equipe_ids = carregar_auditoria_no_alcance(
        session, ator=ator, auditoria_id=auditoria_id
    )
    override = validar_transicao_aprovacao(
        status_atual=auditoria.status,
        revisor_id=ator.id,
        revisor_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
        justificativa_override=dados.justificativa_override,
    )
    auditoria.status = StatusAuditoria.APROVADO
    auditoria.aprovado_por_id = ator.id
    auditoria.atualizado_em = utc_now()
    session.flush()

    detalhes: dict[str, Any] = {"override_administrativo": override}
    if override:
        detalhes["justificativa"] = (dados.justificativa_override or "").strip()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="APROVAR_AUDITORIA",
        ator_id=ator.id,
        detalhes=detalhes,
    )
    session.commit()
    return _recarregar(session, auditoria.id)


def rejeitar_auditoria(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: RejeitarAuditoriaRequest,
) -> Auditoria:
    auditoria, equipe_ids = carregar_auditoria_no_alcance(
        session, ator=ator, auditoria_id=auditoria_id
    )
    validar_transicao_rejeicao(
        status_atual=auditoria.status,
        revisor_id=ator.id,
        revisor_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
        notas_revisao=dados.notas_revisao,
    )
    auditoria.status = StatusAuditoria.EM_ELABORACAO
    auditoria.notas_revisao = dados.notas_revisao.strip()
    auditoria.atualizado_em = utc_now()
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="REJEITAR_AUDITORIA",
        ator_id=ator.id,
    )
    session.commit()
    return _recarregar(session, auditoria.id)


def concluir_auditoria(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: ConcluirAuditoriaRequest,
) -> Auditoria:
    auditoria, equipe_ids = carregar_auditoria_no_alcance(
        session, ator=ator, auditoria_id=auditoria_id
    )
    forcada = validar_transicao_conclusao(
        status_atual=auditoria.status,
        usuario_id=ator.id,
        usuario_role=ator.role,
        equipe_ids=equipe_ids,
        realizado_por_id=auditoria.realizado_por_id,
        contexto_apresentacao=dados.contexto_apresentacao,
        forcar_conclusao=dados.forcar_conclusao,
        justificativa_forcada=dados.justificativa_forcada,
    )
    instante = utc_now()
    auditoria.status = StatusAuditoria.CONCLUIDO
    auditoria.contexto_apresentacao = dados.contexto_apresentacao.strip()
    auditoria.concluido_em = instante
    if auditoria.data_final is None:
        auditoria.data_final = instante.date()
    auditoria.atualizado_em = instante
    session.flush()

    detalhes: dict[str, Any] = {"conclusao_forcada": forcada}
    if forcada:
        detalhes["justificativa"] = (dados.justificativa_forcada or "").strip()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="CONCLUIR_AUDITORIA",
        ator_id=ator.id,
        detalhes=detalhes,
    )
    session.commit()
    return _recarregar(session, auditoria.id)


def _carregar_atividade_da_auditoria(
    session: Session,
    auditoria: Auditoria,
    atividade_id: int,
) -> AtividadeAuditoria:
    atividade = buscar_atividade(session, atividade_id)
    if atividade is None or atividade.auditoria_id != auditoria.id:
        raise RecursoNaoEncontradoError("Atividade não encontrada neste relatório.")
    return atividade


def criar_atividade(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: AtividadeCreateRequest,
) -> Auditoria:
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)
    validar_campos_situacao_atividade(
        situacao=dados.situacao,
        nao_conformidade=dados.nao_conformidade,
        recomendacao=dados.recomendacao,
    )

    atividade = AtividadeAuditoria(
        auditoria_id=auditoria.id,
        realizado_por_id=ator.id,
        **dados.model_dump(),
    )
    session.add(atividade)
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="CRIAR_ATIVIDADE",
        ator_id=ator.id,
        detalhes={"atividade_id": atividade.id},
    )
    session.commit()
    return _recarregar(session, auditoria.id)


def atualizar_atividade(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    atividade_id: int,
    dados: AtividadeUpdateRequest,
) -> Auditoria:
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)
    atividade = _carregar_atividade_da_auditoria(session, auditoria, atividade_id)

    alteracoes = {
        campo: valor
        for campo, valor in dados.model_dump(exclude_unset=True).items()
        if not (valor is None and campo in {"atividade_desc", "situacao"})
    }
    situacao = alteracoes.get("situacao", atividade.situacao)
    validar_campos_situacao_atividade(
        situacao=situacao,
        nao_conformidade=alteracoes.get("nao_conformidade", atividade.nao_conformidade),
        recomendacao=alteracoes.get("recomendacao", atividade.recomendacao),
    )
    inicio = alteracoes.get("periodo_inicio", atividade.periodo_inicio)
    fim = alteracoes.get("periodo_fim", atividade.periodo_fim)
    if inicio is not None and fim is not None and fim < inicio:
        raise RegraDeNegocioError("O fim do período não pode ser anterior ao início.")

    for campo, valor in alteracoes.items():
        setattr(atividade, campo, valor)
    atividade.realizado_por_id = ator.id
    atividade.atualizado_em = utc_now()
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="ATUALIZAR_ATIVIDADE",
        ator_id=ator.id,
        detalhes={"atividade_id": atividade.id, "campos_alterados": sorted(alteracoes)},
    )
    session.commit()
    return _recarregar(session, auditoria.id)


def remover_atividade(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    atividade_id: int,
) -> None:
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)
    atividade = _carregar_atividade_da_auditoria(session, auditoria, atividade_id)

    session.delete(atividade)
    session.flush()
    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="REMOVER_ATIVIDADE",
        ator_id=ator.id,
        detalhes={"atividade_id": atividade_id},
    )
    session.commit()
