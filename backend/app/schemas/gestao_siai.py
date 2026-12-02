from datetime import date, datetime
from decimal import Decimal

from pydantic import Field

from app.domain.enums import SituacaoPendencia
from app.models.entities import PendenciaUnidade, RecuperacaoFinanceira
from app.schemas.common import OrmOutputSchema, StrictInputSchema


class PendenciaCreateRequest(StrictInputSchema):
    descricao: str = Field(..., min_length=5, max_length=5000)
    atividade_origem_id: int | None = Field(default=None, gt=0)
    reincidente: bool = False


class PendenciaUpdateRequest(StrictInputSchema):
    evolucao: str | None = Field(default=None, max_length=5000)
    situacao: SituacaoPendencia | None = None
    reincidente: bool | None = None
    auditoria_solucao_id: int | None = Field(default=None, gt=0)
    data_solucao: date | None = None


class PendenciaOutput(OrmOutputSchema):
    id: int
    filial_id: int
    filial_nome: str
    auditoria_origem_id: int
    auditoria_origem_codigo: str
    atividade_origem_id: int | None
    auditoria_solucao_id: int | None
    auditoria_solucao_codigo: str | None
    descricao: str
    evolucao: str | None
    situacao: SituacaoPendencia
    reincidente: bool
    data_solucao: date | None
    criado_por_id: int
    criado_por_nome: str
    criado_em: datetime
    atualizado_em: datetime


class RecuperacaoCreateRequest(StrictInputSchema):
    valor: Decimal = Field(..., gt=0, max_digits=14, decimal_places=2)
    data_recuperacao: date
    descricao: str = Field(..., min_length=5, max_length=5000)
    atividade_id: int | None = Field(default=None, gt=0)


class RecuperacaoOutput(OrmOutputSchema):
    id: int
    filial_id: int
    filial_nome: str
    auditoria_id: int
    auditoria_codigo: str
    atividade_id: int | None
    valor: Decimal
    data_recuperacao: date
    descricao: str
    registrado_por_id: int
    registrado_por_nome: str
    criado_em: datetime
    atualizado_em: datetime


def montar_pendencia_output(pendencia: PendenciaUnidade) -> PendenciaOutput:
    return PendenciaOutput(
        id=pendencia.id,
        filial_id=pendencia.filial_id,
        filial_nome=pendencia.filial.nome,
        auditoria_origem_id=pendencia.auditoria_origem_id,
        auditoria_origem_codigo=pendencia.auditoria_origem.codigo_relatorio,
        atividade_origem_id=pendencia.atividade_origem_id,
        auditoria_solucao_id=pendencia.auditoria_solucao_id,
        auditoria_solucao_codigo=(
            pendencia.auditoria_solucao.codigo_relatorio
            if pendencia.auditoria_solucao is not None
            else None
        ),
        descricao=pendencia.descricao,
        evolucao=pendencia.evolucao,
        situacao=pendencia.situacao,
        reincidente=pendencia.reincidente,
        data_solucao=pendencia.data_solucao,
        criado_por_id=pendencia.criado_por_id,
        criado_por_nome=pendencia.criado_por.nome_completo,
        criado_em=pendencia.criado_em,
        atualizado_em=pendencia.atualizado_em,
    )


def montar_recuperacao_output(recuperacao: RecuperacaoFinanceira) -> RecuperacaoOutput:
    return RecuperacaoOutput(
        id=recuperacao.id,
        filial_id=recuperacao.filial_id,
        filial_nome=recuperacao.filial.nome,
        auditoria_id=recuperacao.auditoria_id,
        auditoria_codigo=recuperacao.auditoria.codigo_relatorio,
        atividade_id=recuperacao.atividade_id,
        valor=recuperacao.valor,
        data_recuperacao=recuperacao.data_recuperacao,
        descricao=recuperacao.descricao,
        registrado_por_id=recuperacao.registrado_por_id,
        registrado_por_nome=recuperacao.registrado_por.nome_completo,
        criado_em=recuperacao.criado_em,
        atualizado_em=recuperacao.atualizado_em,
    )
