"""Regras puras de calendário e execução de planejamento anual."""

from datetime import date, timedelta
from decimal import Decimal

_DIA_UTIL_MAXIMO_WEEKDAY = 4  # 0=segunda .. 4=sexta


def calcular_dias_uteis(inicio: date, fim: date) -> int:
    """Conta dias úteis (segunda a sexta) de forma inclusiva entre inicio e fim."""
    if fim < inicio:
        raise ValueError("A data final deve ser maior ou igual à data inicial.")
    total_dias = (fim - inicio).days + 1
    return sum(
        1
        for offset in range(total_dias)
        if (inicio + timedelta(days=offset)).weekday() <= _DIA_UTIL_MAXIMO_WEEKDAY
    )


def trimestre_da_data(valor: date) -> int:
    """Retorna o trimestre (1 a 4) correspondente ao mês da data."""
    return ((valor.month - 1) // 3) + 1


def calcular_percentual_execucao(planejado: int, realizado: int) -> Decimal:
    """Calcula percentual realizado/planejado com uma casa decimal."""
    if planejado <= 0:
        return Decimal("0.0")
    return ((Decimal(realizado) / Decimal(planejado)) * Decimal("100")).quantize(Decimal("0.1"))
