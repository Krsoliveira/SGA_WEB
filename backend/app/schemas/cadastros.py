from datetime import datetime

from pydantic import Field, field_validator

from app.schemas.common import OrmOutputSchema, StrictInputSchema


class FilialOutput(OrmOutputSchema):
    id: int
    codigo: int
    nome: str
    cidade: str
    tipo_negocio_id: int
    catalogo_padrao_ids: list[int] = Field(default_factory=list)
    ativa: bool
    criado_em: datetime


class FilialCreateRequest(StrictInputSchema):
    nome: str = Field(..., min_length=2, max_length=120)
    cidade: str = Field(..., min_length=2, max_length=100)
    tipo_negocio_id: int = Field(..., gt=0)
    catalogo_padrao_ids: list[int] = Field(..., min_length=1)
    ativa: bool = True

    @field_validator("nome", "cidade")
    @classmethod
    def rejeitar_vazio(cls, valor: str) -> str:
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("O campo deve conter ao menos 2 caracteres.")
        return limpo


class FilialUpdateRequest(StrictInputSchema):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    cidade: str | None = Field(default=None, min_length=2, max_length=100)
    tipo_negocio_id: int | None = Field(default=None, gt=0)
    catalogo_padrao_ids: list[int] | None = Field(default=None, min_length=1)
    ativa: bool | None = None

    @field_validator("nome", "cidade")
    @classmethod
    def rejeitar_vazio(cls, valor: str | None) -> str | None:
        if valor is None:
            return None
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("O campo deve conter ao menos 2 caracteres.")
        return limpo


class CategoriaOutput(OrmOutputSchema):
    id: int
    codigo: int
    nome: str
    ativa: bool
    criado_em: datetime


class CategoriaCreateRequest(StrictInputSchema):
    nome: str = Field(..., min_length=2, max_length=120)
    ativa: bool = True

    @field_validator("nome")
    @classmethod
    def rejeitar_vazio(cls, valor: str) -> str:
        if len(valor) < 2:
            raise ValueError("O nome da categoria deve conter ao menos 2 caracteres.")
        return valor


class CategoriaUpdateRequest(StrictInputSchema):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    ativa: bool | None = None

    @field_validator("nome")
    @classmethod
    def rejeitar_vazio(cls, valor: str | None) -> str | None:
        if valor is not None and len(valor) < 2:
            raise ValueError("O nome da categoria deve conter ao menos 2 caracteres.")
        return valor
