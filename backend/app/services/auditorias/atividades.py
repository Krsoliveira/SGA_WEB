from sqlalchemy.orm import Session

from app.core.errors import RecursoNaoEncontradoError, RegraDeNegocioError
from app.domain.enums import SituacaoAtividade
from app.domain.policies import exigir_auditoria_em_elaboracao, validar_campos_situacao_atividade
from app.models.base import utc_now
from app.models.entities import AtividadeAuditoria, Auditoria, Usuario
from app.repositories.auditorias_repo import (
    buscar_atividade,
    listar_historico_visitas_atividade,
)
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.schemas.auditorias import (
    AtividadeCreateRequest,
    AtividadeUpdateRequest,
    HistoricoVisitasAtividadeOutput,
    VisitaAnteriorAtividadeOutput,
)
from app.services.auditorias.alcance import (
    carregar_auditoria_resumo_no_alcance,
    equipe_do_ator,
    recarregar_auditoria_completa,
)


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
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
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
    return recarregar_auditoria_completa(session, auditoria.id)


def atualizar_atividade(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    atividade_id: int,
    dados: AtividadeUpdateRequest,
) -> Auditoria:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)
    atividade = _carregar_atividade_da_auditoria(session, auditoria, atividade_id)

    alteracoes = {
        campo: valor
        for campo, valor in dados.model_dump(exclude_unset=True).items()
        if not (valor is None and campo in {"atividade_desc", "situacao"})
    }
    situacao = alteracoes.get("situacao", atividade.situacao)
    nao_realizada = alteracoes.get(
        "nao_realizada_nesta_visita", atividade.nao_realizada_nesta_visita
    )
    if nao_realizada and situacao == SituacaoAtividade.PENDENTE:
        raise RegraDeNegocioError(
            "Marque uma situação definitiva antes de indicar 'não realizada nesta visita'."
        )
    apenas_situacao = set(alteracoes) == {"situacao"}
    if not nao_realizada and not apenas_situacao:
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
    return recarregar_auditoria_completa(session, auditoria.id)


def remover_atividade(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    atividade_id: int,
) -> None:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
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


def obter_historico_visitas_atividade(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    atividade_id: int,
) -> HistoricoVisitasAtividadeOutput:
    auditoria = carregar_auditoria_resumo_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    atividade = _carregar_atividade_da_auditoria(session, auditoria, atividade_id)
    if atividade.catalogo_atividade_uuid is None:
        return HistoricoVisitasAtividadeOutput(
            atividade_id=atividade.id,
            catalogo_atividade_uuid=None,
            visitas=[],
        )

    anteriores = listar_historico_visitas_atividade(
        session,
        filial_id=auditoria.filial_id,
        catalogo_atividade_uuid=atividade.catalogo_atividade_uuid,
        excluir_auditoria_id=auditoria.id,
        usuario_id=ator.id,
        role=ator.role,
        equipe_ids=equipe_do_ator(session, ator),
        limite=2,
    )
    return HistoricoVisitasAtividadeOutput(
        atividade_id=atividade.id,
        catalogo_atividade_uuid=atividade.catalogo_atividade_uuid,
        visitas=[
            VisitaAnteriorAtividadeOutput(
                auditoria_id=auditoria_ant.id,
                codigo_relatorio=auditoria_ant.codigo_relatorio,
                data_inicio=auditoria_ant.data_inicio,
                status=auditoria_ant.status,
                atividade_id=atividade_ant.id,
                situacao=atividade_ant.situacao,
                nao_realizada_nesta_visita=atividade_ant.nao_realizada_nesta_visita,
                periodo_abrangido=atividade_ant.periodo_abrangido,
                horas_gastas=atividade_ant.horas_gastas,
                testes_realizados=atividade_ant.testes_realizados,
                observacao_resumo=atividade_ant.observacao_resumo,
                nao_conformidade=atividade_ant.nao_conformidade,
                recomendacao=atividade_ant.recomendacao,
            )
            for atividade_ant, auditoria_ant in anteriores
        ],
    )
