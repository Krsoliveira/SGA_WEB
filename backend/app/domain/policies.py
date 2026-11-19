from collections.abc import Sequence

from app.core.errors import AcessoNegadoError, ConflitoDeEstadoError, RegraDeNegocioError
from app.domain.enums import (
    SITUACOES_QUE_EXIGEM_PLANO_ACAO,
    Role,
    SituacaoAtividade,
    StatusAuditoria,
)

MIN_CARACTERES_NOTAS_REVISAO = 10
MIN_CARACTERES_JUSTIFICATIVA_OVERRIDE = 15


def exigir_alcance_sobre_auditoria(
    *,
    usuario_id: int,
    usuario_role: Role,
    equipe_ids: set[int],
    realizado_por_id: int,
) -> None:
    """Garante que o usuário só acesse relatórios dentro da sua alçada operacional."""
    if usuario_role == Role.ADMIN:
        return
    if usuario_role == Role.MANAGER and (
        realizado_por_id == usuario_id or realizado_por_id in equipe_ids
    ):
        return
    if usuario_role == Role.AUDITOR and realizado_por_id == usuario_id:
        return
    msg = "Você não possui alcance sobre este relatório de auditoria."
    raise AcessoNegadoError(msg)


def exigir_auditoria_em_elaboracao(status_atual: StatusAuditoria) -> None:
    """Impede alteração de dados, atividades ou anexos fora da etapa de elaboração."""
    if status_atual != StatusAuditoria.EM_ELABORACAO:
        msg = (
            f"Relatório em estado '{status_atual}' está bloqueado para alterações "
            "de atividades e evidências."
        )
        raise ConflitoDeEstadoError(msg)


def validar_campos_situacao_atividade(
    *,
    situacao: SituacaoAtividade,
    nao_conformidade: str | None,
    recomendacao: str | None,
) -> None:
    """Exige ponto de não conformidade e recomendação quando houver desvio ou ressalva."""
    if situacao in SITUACOES_QUE_EXIGEM_PLANO_ACAO:
        nc_limpa = (nao_conformidade or "").strip()
        rec_limpa = (recomendacao or "").strip()
        if not nc_limpa or not rec_limpa:
            msg = (
                "Os campos 'nao_conformidade' e 'recomendacao' são obrigatórios "
                f"para a situação '{situacao}'."
            )
            raise RegraDeNegocioError(msg)


def validar_nc_das_atividades_para_submissao(
    *,
    atividades: Sequence[tuple[SituacaoAtividade, str | None, str | None, bool]],
) -> None:
    """Garante não conformidade e recomendação antes da submissão (preenchimento pode ser posterior à situação)."""
    for situacao, nao_conformidade, recomendacao, nao_realizada_nesta_visita in atividades:
        if nao_realizada_nesta_visita:
            continue
        validar_campos_situacao_atividade(
            situacao=situacao,
            nao_conformidade=nao_conformidade,
            recomendacao=recomendacao,
        )


def validar_transicao_submissao(
    *,
    status_atual: StatusAuditoria,
    usuario_id: int,
    usuario_role: Role,
    equipe_ids: set[int],
    realizado_por_id: int,
    situacoes_atividades: Sequence[SituacaoAtividade],
    atividades_para_nc: Sequence[tuple[SituacaoAtividade, str | None, str | None, bool]] | None = None,
) -> None:
    """Valida todas as pré-condições para submeter um relatório sem mutar o agregado."""
    exigir_alcance_sobre_auditoria(
        usuario_id=usuario_id,
        usuario_role=usuario_role,
        equipe_ids=equipe_ids,
        realizado_por_id=realizado_por_id,
    )
    if status_atual != StatusAuditoria.EM_ELABORACAO:
        msg = "Apenas relatórios em elaboração podem ser submetidos para revisão."
        raise ConflitoDeEstadoError(msg)
    if not situacoes_atividades:
        msg = "Não é permitido submeter um relatório sem atividades registradas."
        raise RegraDeNegocioError(msg)
    if SituacaoAtividade.PENDENTE in situacoes_atividades:
        msg = "Todas as atividades devem ser avaliadas antes da submissão para revisão."
        raise RegraDeNegocioError(msg)
    if atividades_para_nc is not None:
        validar_nc_das_atividades_para_submissao(atividades=atividades_para_nc)


def validar_transicao_aprovacao(
    *,
    status_atual: StatusAuditoria,
    revisor_id: int,
    revisor_role: Role,
    equipe_ids: set[int],
    realizado_por_id: int,
    justificativa_override: str | None = None,
) -> bool:
    """Valida aprovação gerencial respeitando segregação de funções.

    Retorna True quando houve override administrativo explícito que exige registro especial.
    """
    if revisor_role not in (Role.MANAGER, Role.ADMIN):
        raise AcessoNegadoError("Apenas gerentes ou administradores podem aprovar relatórios.")

    exigir_alcance_sobre_auditoria(
        usuario_id=revisor_id,
        usuario_role=revisor_role,
        equipe_ids=equipe_ids,
        realizado_por_id=realizado_por_id,
    )

    if status_atual != StatusAuditoria.PENDENTE_REVISAO:
        msg = "Somente relatórios pendentes de revisão podem ser aprovados."
        raise ConflitoDeEstadoError(msg)

    if revisor_id == realizado_por_id:
        if revisor_role == Role.ADMIN:
            justificativa = (justificativa_override or "").strip()
            if len(justificativa) >= MIN_CARACTERES_JUSTIFICATIVA_OVERRIDE:
                return True
            msg = (
                "Autoaprovação administrativa exige justificativa explícita com ao menos "
                f"{MIN_CARACTERES_JUSTIFICATIVA_OVERRIDE} caracteres."
            )
            raise RegraDeNegocioError(msg)
        msg = "Segregação de funções: o auditor responsável não pode aprovar o próprio relatório."
        raise AcessoNegadoError(msg)

    return False


def validar_transicao_rejeicao(
    *,
    status_atual: StatusAuditoria,
    revisor_id: int,
    revisor_role: Role,
    equipe_ids: set[int],
    realizado_por_id: int,
    notas_revisao: str,
) -> None:
    """Valida devolução do relatório para elaboração com notas obrigatórias."""
    if revisor_role not in (Role.MANAGER, Role.ADMIN):
        raise AcessoNegadoError("Apenas gerentes ou administradores podem devolver relatórios.")

    exigir_alcance_sobre_auditoria(
        usuario_id=revisor_id,
        usuario_role=revisor_role,
        equipe_ids=equipe_ids,
        realizado_por_id=realizado_por_id,
    )

    if status_atual != StatusAuditoria.PENDENTE_REVISAO:
        msg = "Somente relatórios pendentes de revisão podem ser devolvidos para correção."
        raise ConflitoDeEstadoError(msg)

    if len(notas_revisao.strip()) < MIN_CARACTERES_NOTAS_REVISAO:
        msg = (
            "Informe as notas de revisão detalhando os ajustes necessários "
            f"(mínimo de {MIN_CARACTERES_NOTAS_REVISAO} caracteres)."
        )
        raise RegraDeNegocioError(msg)


def validar_transicao_conclusao(
    *,
    status_atual: StatusAuditoria,
    usuario_id: int,
    usuario_role: Role,
    equipe_ids: set[int],
    realizado_por_id: int,
    contexto_apresentacao: str,
    forcar_conclusao: bool = False,
    justificativa_forcada: str | None = None,
) -> bool:
    """Valida encerramento definitivo do relatório.

    Retorna True quando se tratar de conclusão administrativa forçada fora do fluxo normal.
    """
    exigir_alcance_sobre_auditoria(
        usuario_id=usuario_id,
        usuario_role=usuario_role,
        equipe_ids=equipe_ids,
        realizado_por_id=realizado_por_id,
    )

    if status_atual == StatusAuditoria.CONCLUIDO:
        raise ConflitoDeEstadoError("Este relatório já se encontra concluído e arquivado.")

    if not contexto_apresentacao.strip():
        msg = "O registro do contexto da apresentação final é obrigatório para concluir."
        raise RegraDeNegocioError(msg)

    if status_atual == StatusAuditoria.APROVADO:
        return False

    if forcar_conclusao and usuario_role == Role.ADMIN:
        justificativa = (justificativa_forcada or "").strip()
        if len(justificativa) < MIN_CARACTERES_JUSTIFICATIVA_OVERRIDE:
            msg = (
                "Conclusão forçada fora de 'APROVADO' exige justificativa com ao menos "
                f"{MIN_CARACTERES_JUSTIFICATIVA_OVERRIDE} caracteres."
            )
            raise RegraDeNegocioError(msg)
        return True

    msg = "Apenas relatórios aprovados podem ser concluídos no fluxo padrão."
    raise ConflitoDeEstadoError(msg)
