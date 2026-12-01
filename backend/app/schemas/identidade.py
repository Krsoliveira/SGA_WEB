from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import Field, field_validator

from app.schemas.common import OrmOutputSchema, StrictInputSchema

PESO_MINIMO = Decimal("0.001")
PESO_MAXIMO = Decimal("999.999")
MAX_TEXTO_LONGO_PTA = 8000


def _normalizar_texto_opcional(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpo = valor.strip()
    return limpo if limpo else None


class TipoNegocioOutput(OrmOutputSchema):
    id: int
    codigo: str
    nome: str
    ativa: bool
    criado_em: datetime


class TipoNegocioCreateRequest(StrictInputSchema):
    codigo: str = Field(..., min_length=2, max_length=30)
    nome: str = Field(..., min_length=2, max_length=120)
    ativa: bool = True

    @field_validator("codigo", "nome")
    @classmethod
    def nao_vazio(cls, valor: str) -> str:
        valor = valor.strip()
        if len(valor) < 2:
            raise ValueError("O campo deve conter ao menos 2 caracteres.")
        return valor

    @field_validator("codigo")
    @classmethod
    def codigo_maiusculo(cls, valor: str) -> str:
        return valor.strip().upper()


class TipoNegocioUpdateRequest(StrictInputSchema):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    ativa: bool | None = None

    @field_validator("nome")
    @classmethod
    def nao_vazio(cls, valor: str | None) -> str | None:
        if valor is not None and len(valor.strip()) < 2:
            raise ValueError("O nome deve conter ao menos 2 caracteres.")
        return valor.strip() if valor is not None else None


class CatalogoAtividadePadraoOutput(OrmOutputSchema):
    id: int
    uuid: UUID
    tipo_negocio_id: int
    titulo: str
    descricao: str | None
    versao: int
    objetivo: str | None = None
    risco: str | None = None
    norma: str | None = None
    sistema: str | None = None
    passo_a_passo: str | None = None
    teste_modelo: str | None = None
    extensao_modelo: str | None = None
    criterio_modelo: str | None = None
    observacao_modelo: str | None = None
    peso: Decimal
    ativa: bool
    criado_em: datetime
    atualizado_em: datetime


class CatalogoAtividadePadraoCreateRequest(StrictInputSchema):
    tipo_negocio_id: int = Field(..., gt=0)
    titulo: str = Field(..., min_length=2, max_length=300)
    descricao: str | None = Field(default=None, max_length=5000)
    objetivo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    risco: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    norma: str | None = Field(default=None, max_length=255)
    sistema: str | None = Field(default=None, max_length=160)
    passo_a_passo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    teste_modelo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    extensao_modelo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    criterio_modelo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    observacao_modelo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    peso: Decimal = Field(default=Decimal("1.0"), gt=0)
    ativa: bool = True

    @field_validator("titulo")
    @classmethod
    def titulo_valido(cls, valor: str) -> str:
        valor = valor.strip()
        if len(valor) < 2:
            raise ValueError("O título deve conter ao menos 2 caracteres.")
        return valor

    @field_validator(
        "descricao",
        "objetivo",
        "risco",
        "norma",
        "sistema",
        "passo_a_passo",
        "teste_modelo",
        "extensao_modelo",
        "criterio_modelo",
        "observacao_modelo",
    )
    @classmethod
    def normalizar_opcional(cls, valor: str | None) -> str | None:
        return _normalizar_texto_opcional(valor)

    @field_validator("peso")
    @classmethod
    def peso_no_intervalo(cls, valor: Decimal) -> Decimal:
        if valor < PESO_MINIMO or valor > PESO_MAXIMO:
            msg = f"Peso deve estar entre {PESO_MINIMO} e {PESO_MAXIMO}."
            raise ValueError(msg)
        return valor


class CatalogoAtividadePadraoUpdateRequest(StrictInputSchema):
    titulo: str | None = Field(default=None, min_length=2, max_length=300)
    descricao: str | None = Field(default=None, max_length=5000)
    objetivo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    risco: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    norma: str | None = Field(default=None, max_length=255)
    sistema: str | None = Field(default=None, max_length=160)
    passo_a_passo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    teste_modelo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    extensao_modelo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    criterio_modelo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    observacao_modelo: str | None = Field(default=None, max_length=MAX_TEXTO_LONGO_PTA)
    peso: Decimal | None = Field(default=None, gt=0)
    ativa: bool | None = None

    @field_validator("titulo")
    @classmethod
    def titulo_valido(cls, valor: str | None) -> str | None:
        if valor is not None and len(valor.strip()) < 2:
            raise ValueError("O título deve conter ao menos 2 caracteres.")
        return valor.strip() if valor is not None else None

    @field_validator(
        "descricao",
        "objetivo",
        "risco",
        "norma",
        "sistema",
        "passo_a_passo",
        "teste_modelo",
        "extensao_modelo",
        "criterio_modelo",
        "observacao_modelo",
    )
    @classmethod
    def normalizar_opcional(cls, valor: str | None) -> str | None:
        return _normalizar_texto_opcional(valor)

    @field_validator("peso")
    @classmethod
    def peso_no_intervalo(cls, valor: Decimal | None) -> Decimal | None:
        if valor is None:
            return None
        if valor < PESO_MINIMO or valor > PESO_MAXIMO:
            msg = f"Peso deve estar entre {PESO_MINIMO} e {PESO_MAXIMO}."
            raise ValueError(msg)
        return valor


class CatalogoPesoHistoricoOutput(OrmOutputSchema):
    id: int
    catalogo_atividade_id: int
    peso_anterior: Decimal
    peso_novo: Decimal
    alterado_por_id: int
    alterado_em: datetime


class CatalogoVersaoHistoricoOutput(OrmOutputSchema):
    id: int
    catalogo_atividade_id: int
    versao: int
    titulo: str
    descricao: str | None
    objetivo: str | None
    risco: str | None
    norma: str | None
    sistema: str | None
    passo_a_passo: str | None
    teste_modelo: str | None
    extensao_modelo: str | None
    criterio_modelo: str | None
    observacao_modelo: str | None
    alterado_por_id: int
    alterado_em: datetime
