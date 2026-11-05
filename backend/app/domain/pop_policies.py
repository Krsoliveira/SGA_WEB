from app.core.errors import AcessoNegadoError, ConflitoDeEstadoError, RegraDeNegocioError
from app.domain.enums import Role, StatusPOP


def exigir_alcance_leitura_pop(
    *,
    usuario_id: int,
    usuario_role: Role,
    autor_id: int,
    status_atual: StatusPOP,
) -> None:
    """Garante que auditores só visualizem POPs publicados ou rascunhos de própria autoria."""
    if usuario_role in (Role.ADMIN, Role.MANAGER):
        return
    if status_atual == StatusPOP.PUBLICADO or autor_id == usuario_id:
        return
    raise AcessoNegadoError("Você não possui permissão para visualizar este POP.")


def exigir_alcance_autoria_ou_gestao_pop(
    *,
    usuario_id: int,
    usuario_role: Role,
    autor_id: int,
) -> None:
    """Permite operação ao autor original do POP ou a gestores (MANAGER/ADMIN)."""
    if usuario_role in (Role.ADMIN, Role.MANAGER):
        return
    if usuario_role == Role.AUDITOR and autor_id == usuario_id:
        return
    raise AcessoNegadoError("Você não possui alcance para alterar este POP.")


def exigir_pop_em_rascunho(status_atual: StatusPOP) -> None:
    """Bloqueia edições diretas de metadados ou passos fora do estado RASCUNHO."""
    if status_atual != StatusPOP.RASCUNHO:
        msg = (
            f"POP em estado '{status_atual}' está bloqueado para edição direta. "
            "Apenas POPs em rascunho podem ser alterados."
        )
        raise ConflitoDeEstadoError(msg)


def validar_submissao_pop(
    *,
    usuario_id: int,
    usuario_role: Role,
    autor_id: int,
    status_atual: StatusPOP,
    total_passos: int,
) -> None:
    """Valida transição RASCUNHO -> PENDENTE_REVISAO exigindo ao menos um passo."""
    exigir_alcance_autoria_ou_gestao_pop(
        usuario_id=usuario_id,
        usuario_role=usuario_role,
        autor_id=autor_id,
    )
    if status_atual != StatusPOP.RASCUNHO:
        raise ConflitoDeEstadoError("Apenas POPs em rascunho podem ser submetidos para revisão.")
    if total_passos < 1:
        raise RegraDeNegocioError("Adicione ao menos um passo estruturado antes de submeter o POP.")


def validar_publicacao_pop(
    *,
    revisor_role: Role,
    status_atual: StatusPOP,
    total_passos: int,
    categoria_ativa: bool,
) -> None:
    """Valida publicação oficial (PENDENTE_REVISAO ou RASCUNHO -> PUBLICADO) por gestor."""
    if revisor_role not in (Role.MANAGER, Role.ADMIN):
        raise AcessoNegadoError("Apenas gerentes e administradores podem publicar POPs.")
    if status_atual not in (StatusPOP.PENDENTE_REVISAO, StatusPOP.RASCUNHO):
        msg = f"Não é possível publicar um POP a partir do estado '{status_atual}'."
        raise ConflitoDeEstadoError(msg)
    if not categoria_ativa:
        raise RegraDeNegocioError("Não é permitido publicar POP vinculado a categoria inativa.")
    if total_passos < 1:
        raise RegraDeNegocioError("Não é permitido publicar um POP sem passos estruturados.")


def validar_devolucao_pop(
    *,
    revisor_role: Role,
    status_atual: StatusPOP,
) -> None:
    """Valida devolução de POP em revisão para rascunho."""
    if revisor_role not in (Role.MANAGER, Role.ADMIN):
        raise AcessoNegadoError("Apenas gerentes e administradores podem devolver POPs.")
    if status_atual != StatusPOP.PENDENTE_REVISAO:
        raise ConflitoDeEstadoError("Somente POPs pendentes de revisão podem ser devolvidos.")


def validar_arquivamento_pop(
    *,
    revisor_role: Role,
    status_atual: StatusPOP,
) -> None:
    """Valida arquivamento de POP publicado preservando rastreabilidade histórica."""
    if revisor_role not in (Role.MANAGER, Role.ADMIN):
        raise AcessoNegadoError("Apenas gerentes e administradores podem arquivar POPs.")
    if status_atual != StatusPOP.PUBLICADO:
        raise ConflitoDeEstadoError("Apenas POPs publicados podem ser arquivados.")


def validar_exclusao_fisica_pop(
    *,
    usuario_id: int,
    usuario_role: Role,
    autor_id: int,
    status_atual: StatusPOP,
    referenciado_em_auditorias: bool,
) -> None:
    """Impede exclusão física de POP fora de rascunho ou já referenciado por auditorias."""
    exigir_alcance_autoria_ou_gestao_pop(
        usuario_id=usuario_id,
        usuario_role=usuario_role,
        autor_id=autor_id,
    )
    if referenciado_em_auditorias or status_atual != StatusPOP.RASCUNHO:
        msg = (
            "POPs publicados, em revisão, arquivados ou já vinculados a auditorias históricas "
            "não podem ser excluídos fisicamente; utilize o arquivamento."
        )
        raise ConflitoDeEstadoError(msg)

