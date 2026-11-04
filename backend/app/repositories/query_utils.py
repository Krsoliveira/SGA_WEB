from dataclasses import dataclass

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

LIKE_ESCAPE_CHAR = "\\"
MAX_PAGE_SIZE = 100
DEFAULT_PAGE_SIZE = 20


def escapar_like(termo: str) -> str:
    """Escapa '\\', '%' e '_' para evitar que curingas do cliente casem com tudo."""
    return (
        termo.replace(LIKE_ESCAPE_CHAR, LIKE_ESCAPE_CHAR * 2)
        .replace("%", f"{LIKE_ESCAPE_CHAR}%")
        .replace("_", f"{LIKE_ESCAPE_CHAR}_")
    )


def padrao_contem_like(termo: str) -> str:
    """Retorna padrão '%termo_escapado%' seguro para uso com ESCAPE '\\'."""
    return f"%{escapar_like(termo.strip())}%"


@dataclass(frozen=True, slots=True)
class PaginaResultado[T]:
    items: list[T]
    total: int
    page: int
    size: int

    @property
    def total_pages(self) -> int:
        if self.total == 0:
            return 0
        return (self.total + self.size - 1) // self.size


def paginar_consulta[T](
    session: Session,
    stmt: Select[T],
    *,
    page: int = 1,
    size: int = DEFAULT_PAGE_SIZE,
) -> PaginaResultado[T]:
    """Executa contagem total e busca paginada aplicando teto estrito de página."""
    pagina_segura = max(1, page)
    tamanho_seguro = min(MAX_PAGE_SIZE, max(1, size))
    offset = (pagina_segura - 1) * tamanho_seguro

    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = int(session.scalar(count_stmt) or 0)
    itens = list(session.scalars(stmt.offset(offset).limit(tamanho_seguro)).all())

    return PaginaResultado(
        items=itens,
        total=total,
        page=pagina_segura,
        size=tamanho_seguro,
    )
