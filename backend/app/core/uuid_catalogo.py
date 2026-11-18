"""UUID do catálogo de atividades padrão (identidade estável entre visitas)."""

import uuid
from uuid import UUID, uuid4


def gerar_uuid_catalogo() -> UUID:
    """Preferir UUID v7 (ordenável, índice amigável); fallback v4 no Python abaixo de 3.14."""
    if hasattr(uuid, "uuid7"):
        return uuid.uuid7()
    return uuid4()
