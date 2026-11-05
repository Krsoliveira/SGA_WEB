from datetime import datetime

from pydantic import Field, field_validator

from app.domain.enums import StatusPOP, TipoBlocoPOP
from app.schemas.common import OrmOutputSchema, StrictInputSchema

MAX_PASSOS_POR_POP = 200
MAX_TAMANHO_CONTEUDO_PASSO = 10_000


class PassoPOPInput(StrictInputSchema):
    tipo: TipoBlocoPOP = TipoBlocoPOP.TEXTO
    conteudo: str = Field(..., min_length=1, max_length=MAX_TAMANHO_CONTEUDO_PASSO)

    @field_validator("conteudo")
    @classmethod
    def validar_conteudo_nao_vazio(cls, valor: str) -> str:
        if not valor:
            raise ValueError("O conteúdo do bloco não pode estar vazio.")
        return valor


class PassoPOPOutput(OrmOutputSchema):
    id: int
    tipo: TipoBlocoPOP
    conteudo: str
    ordem: int


class POPCreateRequest(StrictInputSchema):
    titulo: str = Field(..., min_length=3, max_length=200)
    categoria_id: int = Field(..., gt=0)
    passos: list[PassoPOPInput] = Field(default_factory=list, max_length=MAX_PASSOS_POR_POP)

    @field_validator("titulo")
    @classmethod
    def validar_titulo(cls, valor: str) -> str:
        if len(valor) < 3:
            raise ValueError("O título do POP deve conter ao menos 3 caracteres.")
        return valor


class POPUpdateRequest(StrictInputSchema):
    titulo: str | None = Field(default=None, min_length=3, max_length=200)
    categoria_id: int | None = Field(default=None, gt=0)

    @field_validator("titulo")
    @classmethod
    def validar_titulo(cls, valor: str | None) -> str | None:
        if valor is not None and len(valor) < 3:
            raise ValueError("O título do POP deve conter ao menos 3 caracteres.")
        return valor


class POPSubstituirPassosRequest(StrictInputSchema):
    passos: list[PassoPOPInput] = Field(..., max_length=MAX_PASSOS_POR_POP)


class POPResumoOutput(OrmOutputSchema):
    id: int
    titulo: str
    status: StatusPOP
    categoria_id: int
    autor_id: int
    criado_em: datetime
    atualizado_em: datetime


class POPDetalheOutput(POPResumoOutput):
    passos: list[PassoPOPOutput]

