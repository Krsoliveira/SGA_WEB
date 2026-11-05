from typing import Any

from pydantic import BaseModel, ConfigDict

from app.repositories.query_utils import PaginaResultado


class StrictInputSchema(BaseModel):
    """Schema base de entrada com proibição estrita de campos extras (anti-mass assignment)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class StrictRawPasswordSchema(BaseModel):
    """Schema base para payloads com senha, preservando espaços intencionais na senha."""

    model_config = ConfigDict(extra="forbid")


class OrmOutputSchema(BaseModel):
    """Schema base de saída compatível com entidades SQLAlchemy."""

    model_config = ConfigDict(from_attributes=True)


class PaginaResponse[T](BaseModel):
    """Envelope padronizado de resposta paginada em toda a API."""

    items: list[T]
    total: int
    page: int
    size: int
    total_pages: int

    @classmethod
    def from_resultado(
        cls,
        resultado: PaginaResultado[Any],
        items: list[T],
    ) -> "PaginaResponse[T]":
        return cls(
            items=items,
            total=resultado.total,
            page=resultado.page,
            size=resultado.size,
            total_pages=resultado.total_pages,
        )

