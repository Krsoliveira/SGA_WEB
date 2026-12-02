from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, model_validator

from app.domain.enums import SituacaoCronograma
from app.models.entities import CronogramaVisita
from app.schemas.common import OrmOutputSchema, StrictInputSchema

ANO_MINIMO_PLANEJAMENTO = 2020
ANO_MAXIMO_PLANEJAMENTO = 2100


class PlanejamentoUpsertRequest(StrictInputSchema):
    t1_planejado: int = Field(..., ge=0, le=99)
    t2_planejado: int = Field(..., ge=0, le=99)
    t3_planejado: int = Field(..., ge=0, le=99)
    t4_planejado: int = Field(..., ge=0, le=99)
    observacao: str | None = Field(default=None, max_length=2000)


class LinhaPlanejamentoAnualOutput(BaseModel):
    filial_id: int
    filial_codigo: int
    filial_nome: str
    filial_uf: str | None
    ano: int
    t1_planejado: int
    t1_realizado: int
    t2_planejado: int
    t2_realizado: int
    t3_planejado: int
    t3_realizado: int
    t4_planejado: int
    t4_realizado: int
    total_planejado: int
    total_realizado: int
    percentual_execucao: Decimal
    observacao: str | None


class MatrizPlanejamentoAnualOutput(BaseModel):
    ano: int
    total_planejado: int
    total_realizado: int
    percentual_execucao: Decimal
    itens: list[LinhaPlanejamentoAnualOutput]


class CronogramaCreateRequest(StrictInputSchema):
    filial_id: int = Field(..., gt=0)
    auditor_lider_id: int | None = Field(default=None, gt=0)
    auditoria_id: int | None = Field(default=None, gt=0)
    data_inicio_prevista: date
    data_fim_prevista: date
    dias_uteis_previstos: int | None = Field(default=None, ge=1)
    observacao: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def _validar_intervalo_previsto(self) -> "CronogramaCreateRequest":
        if self.data_fim_prevista < self.data_inicio_prevista:
            raise ValueError(
                "A data final prevista deve ser maior ou igual à data inicial prevista."
            )
        if not (
            ANO_MINIMO_PLANEJAMENTO <= self.data_inicio_prevista.year <= ANO_MAXIMO_PLANEJAMENTO
        ):
            raise ValueError(
                f"O ano da data inicial prevista deve estar entre "
                f"{ANO_MINIMO_PLANEJAMENTO} e {ANO_MAXIMO_PLANEJAMENTO}."
            )
        return self


class CronogramaUpdateRequest(StrictInputSchema):
    auditor_lider_id: int | None = Field(default=None, gt=0)
    auditoria_id: int | None = Field(default=None, gt=0)
    data_inicio_prevista: date | None = None
    data_fim_prevista: date | None = None
    dias_uteis_previstos: int | None = Field(default=None, ge=1)
    data_inicio_realizada: date | None = None
    data_fim_realizada: date | None = None
    dias_uteis_realizados: int | None = Field(default=None, ge=1)
    situacao: SituacaoCronograma | None = None
    observacao: str | None = Field(default=None, max_length=2000)


class CronogramaVisitaOutput(OrmOutputSchema):
    id: int
    ano: int
    trimestre: int
    filial_id: int
    filial_nome: str
    auditor_lider_id: int | None
    auditor_lider_nome: str | None
    auditoria_id: int | None
    auditoria_codigo: str | None
    data_inicio_prevista: date
    data_fim_prevista: date
    dias_uteis_previstos: int
    data_inicio_realizada: date | None
    data_fim_realizada: date | None
    dias_uteis_realizados: int | None
    situacao: SituacaoCronograma
    observacao: str | None
    criado_por_id: int
    criado_em: datetime
    atualizado_em: datetime


def montar_cronograma_output(visita: CronogramaVisita) -> CronogramaVisitaOutput:
    return CronogramaVisitaOutput(
        id=visita.id,
        ano=visita.ano,
        trimestre=visita.trimestre,
        filial_id=visita.filial_id,
        filial_nome=visita.filial.nome,
        auditor_lider_id=visita.auditor_lider_id,
        auditor_lider_nome=(
            visita.auditor_lider.nome_completo if visita.auditor_lider is not None else None
        ),
        auditoria_id=visita.auditoria_id,
        auditoria_codigo=(
            visita.auditoria.codigo_relatorio if visita.auditoria is not None else None
        ),
        data_inicio_prevista=visita.data_inicio_prevista,
        data_fim_prevista=visita.data_fim_prevista,
        dias_uteis_previstos=visita.dias_uteis_previstos,
        data_inicio_realizada=visita.data_inicio_realizada,
        data_fim_realizada=visita.data_fim_realizada,
        dias_uteis_realizados=visita.dias_uteis_realizados,
        situacao=visita.situacao,
        observacao=visita.observacao,
        criado_por_id=visita.criado_por_id,
        criado_em=visita.criado_em,
        atualizado_em=visita.atualizado_em,
    )
