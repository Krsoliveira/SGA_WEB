from sqlalchemy.orm import Session

from app.core.errors import RegraDeNegocioError
from app.domain.policies import exigir_auditoria_em_elaboracao
from app.models.entities import Auditoria, CatalogoAtividadePadrao, Usuario
from app.repositories.filial_catalogo_repo import (
    adicionar_vinculos_filial_catalogo,
    listar_catalogo_ativo_por_ids,
    listar_catalogo_ids_da_filial,
)
from app.repositories.identidade_repo import listar_catalogo_ativo_por_tipo_negocio
from app.repositories.trilha_repo import registrar_trilha_auditoria
from app.schemas.auditorias import AtividadeCatalogoIncluirRequest
from app.services.auditorias.abertura_catalogo import montar_atividades_de_catalogo_ids
from app.services.auditorias.alcance import (
    carregar_auditoria_no_alcance,
    recarregar_auditoria_completa,
)


def _catalogo_ja_no_relatorio(auditoria: Auditoria, catalogo_id: int) -> bool:
    return any(
        item.catalogo_atividade_id == catalogo_id
        for item in auditoria.atividades
        if item.catalogo_atividade_id is not None
    )


def listar_catalogo_nao_vinculado_a_filial(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
) -> list[CatalogoAtividadePadrao]:
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)
    filial = auditoria.filial
    vinculados = set(listar_catalogo_ids_da_filial(session, filial.id))
    ja_no_relatorio = {
        item.catalogo_atividade_id
        for item in auditoria.atividades
        if item.catalogo_atividade_id is not None
    }
    candidatos = listar_catalogo_ativo_por_tipo_negocio(session, filial.tipo_negocio_id)
    return [
        item for item in candidatos if item.id not in vinculados and item.id not in ja_no_relatorio
    ]


def incluir_atividade_do_catalogo(
    session: Session,
    *,
    ator: Usuario,
    auditoria_id: int,
    dados: AtividadeCatalogoIncluirRequest,
) -> Auditoria:
    auditoria, _ = carregar_auditoria_no_alcance(session, ator=ator, auditoria_id=auditoria_id)
    exigir_auditoria_em_elaboracao(auditoria.status)
    filial = auditoria.filial
    catalogo_id = dados.catalogo_atividade_id
    vinculados = set(listar_catalogo_ids_da_filial(session, filial.id))

    if catalogo_id in vinculados:
        raise RegraDeNegocioError(
            "Esta atividade já pertence ao pacote padrão da unidade e consta no relatório."
        )
    if _catalogo_ja_no_relatorio(auditoria, catalogo_id):
        raise RegraDeNegocioError("Esta atividade do catálogo já foi incluída neste relatório.")

    encontrados = listar_catalogo_ativo_por_ids(
        session,
        catalogo_ids=[catalogo_id],
        tipo_negocio_id=filial.tipo_negocio_id,
    )
    if len(encontrados) != 1:
        raise RegraDeNegocioError(
            "Atividade deve estar ativa e pertencer ao tipo de negócio da unidade."
        )

    novas = montar_atividades_de_catalogo_ids(
        session,
        catalogo_ids=[catalogo_id],
        tipo_negocio_id=filial.tipo_negocio_id,
    )
    auditoria.atividades.extend(novas)

    detalhes: dict[str, object] = {
        "catalogo_atividade_id": catalogo_id,
        "perpetuar_na_unidade": dados.perpetuar_na_unidade,
    }
    if dados.perpetuar_na_unidade:
        adicionar_vinculos_filial_catalogo(session, filial_id=filial.id, catalogo_ids=[catalogo_id])
        detalhes["vinculo_filial_adicionado"] = True

    registrar_trilha_auditoria(
        session,
        entidade="Auditoria",
        entidade_id=auditoria.id,
        acao="INCLUIR_ATIVIDADE_CATALOGO",
        ator_id=ator.id,
        detalhes=detalhes,
    )
    session.commit()
    return recarregar_auditoria_completa(session, auditoria.id)
