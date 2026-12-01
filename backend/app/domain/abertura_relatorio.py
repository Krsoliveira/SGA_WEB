"""Regras puras de abertura de relatório (herança do catálogo por tipo de negócio)."""

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True, slots=True)
class CatalogoAtividadeAbertura:
    """Snapshot imutável usado ao instanciar linhas na abertura do relatório."""

    catalogo_atividade_id: int
    catalogo_atividade_uuid: UUID
    titulo: str
    descricao: str | None
    peso: Decimal
    teste_modelo: str | None = None
    extensao_modelo: str | None = None
    criterio_modelo: str | None = None
    observacao_modelo: str | None = None


def atividade_eh_avulsa(
    *,
    catalogo_atividade_id: int | None,
    catalogo_atividade_uuid: UUID | None,
) -> bool:
    """Atividade avulsa não referencia catálogo (sem vínculo permanente ao template)."""
    return catalogo_atividade_id is None and catalogo_atividade_uuid is None
