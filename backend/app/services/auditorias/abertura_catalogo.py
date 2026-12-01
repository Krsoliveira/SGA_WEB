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
            teste_modelo=item.teste_modelo,
            extensao_modelo=item.extensao_modelo,
            criterio_modelo=item.criterio_modelo,
            observacao_modelo=item.observacao_modelo,
        )
        for item in itens
    ]


def montar_atividade_a_partir_catalogo(
    origem: CatalogoAtividadeAbertura,
) -> AtividadeAuditoria:
    testes = origem.teste_modelo if origem.teste_modelo is not None else origem.descricao
    extensao = origem.extensao_modelo[:200] if origem.extensao_modelo is not None else None
    return AtividadeAuditoria(
        catalogo_atividade_id=origem.catalogo_atividade_id,
        catalogo_atividade_uuid=origem.catalogo_atividade_uuid,
        peso_catalogo=origem.peso,
        atividade_desc=origem.titulo[:300],
        testes_realizados=testes,
        extensao_exames=extensao,
        criterio_amostragem=origem.criterio_modelo,
        observacao_resumo=origem.observacao_modelo,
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


def montar_atividades_de_catalogo_ids(
    session: Session,
    *,
    catalogo_ids: list[int],
    tipo_negocio_id: int,
) -> list[AtividadeAuditoria]:
    from app.repositories.filial_catalogo_repo import listar_catalogo_ativo_por_ids

    itens = listar_catalogo_ativo_por_ids(
        session,
        catalogo_ids=catalogo_ids,
        tipo_negocio_id=tipo_negocio_id,
    )
    orden = {cid: pos for pos, cid in enumerate(catalogo_ids)}
    itens.sort(key=lambda item: orden.get(item.id, item.id))
    return [
        montar_atividade_a_partir_catalogo(
            CatalogoAtividadeAbertura(
                catalogo_atividade_id=item.id,
                catalogo_atividade_uuid=item.uuid,
                titulo=item.titulo,
                descricao=item.descricao,
                peso=item.peso,
                teste_modelo=item.teste_modelo,
                extensao_modelo=item.extensao_modelo,
                criterio_modelo=item.criterio_modelo,
                observacao_modelo=item.observacao_modelo,
            )
        )
        for item in itens
    ]
