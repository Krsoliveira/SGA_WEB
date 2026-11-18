from decimal import Decimal

from sqlalchemy.orm import Session

from app.domain.abertura_relatorio import CatalogoAtividadeAbertura
from app.domain.enums import SituacaoAtividade
from app.models.entities import AtividadeAuditoria
from app.repositories.identidade_repo import listar_catalogo_ativo_por_tipo_negocio


def listar_catalogo_para_abertura(
    session: Session,
    *,
    tipo_negocio_id: int,
) -> list[CatalogoAtividadeAbertura]:
    itens = listar_catalogo_ativo_por_tipo_negocio(session, tipo_negocio_id)
    return [
        CatalogoAtividadeAbertura(
            catalogo_atividade_id=item.id,
            catalogo_atividade_uuid=item.uuid,
            titulo=item.titulo,
            descricao=item.descricao,
            peso=Decimal(item.peso),
        )
        for item in itens
    ]


def montar_atividade_a_partir_catalogo(
    origem: CatalogoAtividadeAbertura,
) -> AtividadeAuditoria:
    return AtividadeAuditoria(
        catalogo_atividade_id=origem.catalogo_atividade_id,
        catalogo_atividade_uuid=origem.catalogo_atividade_uuid,
        peso_catalogo=origem.peso,
        atividade_desc=origem.titulo[:300],
        testes_realizados=origem.descricao,
        situacao=SituacaoAtividade.PENDENTE,
        nao_realizada_nesta_visita=False,
    )


def montar_atividades_herdadas_do_catalogo(
    session: Session,
    *,
    tipo_negocio_id: int,
) -> list[AtividadeAuditoria]:
    return [
        montar_atividade_a_partir_catalogo(origem)
        for origem in listar_catalogo_para_abertura(session, tipo_negocio_id=tipo_negocio_id)
    ]
