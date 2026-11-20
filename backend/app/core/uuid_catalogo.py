"""UUID do catálogo de atividades padrão (identidade estável entre visitas)."""

import os
import time
import uuid
from typing import cast
from uuid import UUID

# Igual ao CPython 3.14 (RFC 9562 version + variant bits).
_RFC_4122_VERSION_7_FLAGS = 0x7000_8000_0000_0000_0000

_ultimo_timestamp_v7_ms: int | None = None
_ultimo_contador_v7: int = 0


def _uuid7_contador_e_cauda() -> tuple[int, int]:
    rand = int.from_bytes(os.urandom(10))
    contador = (rand >> 32) & 0x1FF_FFFF_FFFF
    cauda = rand & 0xFFFF_FFFF
    return contador, cauda


def _uuid7_compat() -> UUID:
    """UUID v7 para Python abaixo de 3.14 (mesma lógica da stdlib)."""
    global _ultimo_timestamp_v7_ms, _ultimo_contador_v7

    nanoseconds = time.time_ns()
    timestamp_ms = nanoseconds // 1_000_000

    if _ultimo_timestamp_v7_ms is None or timestamp_ms > _ultimo_timestamp_v7_ms:
        contador, cauda = _uuid7_contador_e_cauda()
    else:
        if timestamp_ms < _ultimo_timestamp_v7_ms:
            timestamp_ms = _ultimo_timestamp_v7_ms + 1
        contador = _ultimo_contador_v7 + 1
        if contador > 0x3FF_FFFF_FFFF:
            timestamp_ms += 1
            contador, cauda = _uuid7_contador_e_cauda()
        else:
            cauda = int.from_bytes(os.urandom(4))

    unix_ts_ms = timestamp_ms & 0xFFFF_FFFF_FFFF
    counter_msbs = contador >> 30
    counter_hi = counter_msbs & 0x0FFF
    counter_lo = contador & 0x3FFF_FFFF
    cauda &= 0xFFFF_FFFF

    int_uuid_7 = unix_ts_ms << 80
    int_uuid_7 |= counter_hi << 64
    int_uuid_7 |= counter_lo << 32
    int_uuid_7 |= cauda
    int_uuid_7 |= _RFC_4122_VERSION_7_FLAGS
    resultado = UUID(int=int_uuid_7)

    _ultimo_timestamp_v7_ms = timestamp_ms
    _ultimo_contador_v7 = contador
    return resultado


def gerar_uuid_catalogo() -> UUID:
    """Sempre RFC 9562 UUID v7 (stdlib 3.14+ ou implementação compatível)."""
    if hasattr(uuid, "uuid7"):
        return cast(UUID, uuid.uuid7())
    return _uuid7_compat()
