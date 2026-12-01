import re
from datetime import datetime

from pydantic import Field, field_validator, model_validator

from app.schemas.common import OrmOutputSchema, StrictInputSchema

PADRAO_UF = re.compile(r"^[A-Z]{2}$")


def _normalizar_uf(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpo = valor.strip().upper()
    if not limpo:
        return None
    if not PADRAO_UF.match(limpo):
        raise ValueError("UF inválida: informe exatamente 2 letras (ex.: SP).")
    return limpo


def _normalizar_texto_opcional(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpo = valor.strip()
    return limpo or None


class FilialCatalogoItemInput(StrictInputSchema):
    catalogo_atividade_id: int = Field(..., gt=0)
    obrigatoria: bool = True


class FilialCatalogoItemOutput(OrmOutputSchema):
    catalogo_atividade_id: int = Field(..., gt=0)
    obrigatoria: bool = True


class FilialOutput(OrmOutputSchema):
    id: int
    codigo: int
    nome: str
    cidade: str
    uf: str | None = None
    gestor_nome: str | None = None
    gestor_tratamento: str | None = None
    centro_custo: str | None = None
    tipo_negocio_id: int
    catalogo_padrao_ids: list[int] = Field(default_factory=list)
    catalogo_itens: list[FilialCatalogoItemOutput] = Field(default_factory=list)
    ativa: bool
    criado_em: datetime


class FilialCreateRequest(StrictInputSchema):
    nome: str = Field(..., min_length=2, max_length=120)
    cidade: str = Field(..., min_length=2, max_length=100)
    uf: str | None = None
    gestor_nome: str | None = Field(default=None, max_length=160)
    gestor_tratamento: str | None = Field(default=None, max_length=20)
    centro_custo: str | None = Field(default=None, max_length=60)
    tipo_negocio_id: int = Field(..., gt=0)
    catalogo_padrao_ids: list[int] | None = Field(default=None, min_length=1)
    catalogo_itens: list[FilialCatalogoItemInput] | None = Field(default=None, min_length=1)
    ativa: bool = True

    @field_validator("nome", "cidade")
    @classmethod
    def rejeitar_vazio(cls, valor: str) -> str:
        limpo = valor.strip()
        if len(limpo) < 2:
            raise ValueError("O campo deve conter ao menos 2 caracteres.")
        return limpo

    @field_validator("uf")
    @classmethod
    def validar_uf(cls, valor: str | None) -> str | None:
        return _normalizar_uf(valor)

    @field_validator("gestor_nome", "gestor_tratamento", "centro_custo")
    @classmethod
    def normalizar_opcionais(cls, valor: str | None) -> str | None:
        return _normalizar_texto_opcional(valor)

    @model_validator(mode="after")
    def exigir_pacote_catalogo(self) -> "FilialCreateRequest":
        if not self.catalogo_itens and not self.catalogo_padrao_ids:
            raise ValueError("Informe ao menos uma atividade padrão no pacote da unidade.")
        return self


class FilialUpdateRequest(StrictInputSchema):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    cidade: str | None = Field(default=None, min_length=2, max_length=100)
    uf: str | None = None
    gestor_nome: str | None = Field(default=None, max_length=160)
    gestor_tratamento: str | None = Field(default=None, max_length=20)
    centro_custo: str | None = Field(default=None, max_length=60)
    tipo_negocio_id: int | None = Field(default=None, gt=0)
    catalogo_padrao_ids: list[int] | None = Field(default=None, min_length=1)
    catalogo_itens: list[FilialCatalogoItemInput] | None = Field(default=None, min_length=1)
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

    @field_validator("uf")
    @classmethod
    def validar_uf(cls, valor: str | None) -> str | None:
        return _normalizar_uf(valor)

    @field_validator("gestor_nome", "gestor_tratamento", "centro_custo")
    @classmethod
    def normalizar_opcionais(cls, valor: str | None) -> str | None:
        return _normalizar_texto_opcional(valor)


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
