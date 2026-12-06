import math
import time
from collections import OrderedDict
from collections.abc import Callable
from threading import Lock

from fastapi import Request

from app.core.errors import LimiteDeRequisicoesError

DEFAULT_LOGIN_MAX_ATTEMPTS = 5
DEFAULT_LOGIN_WINDOW_SECONDS = 60.0
DEFAULT_RATE_LIMIT_MAX_KEYS = 4096


def extrair_ip_cliente_confiavel(request: Request) -> str:
    """Obtém o endereço remoto direto da conexão TCP, ignorando X-Forwarded-For do cliente."""
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class SlidingWindowRateLimiter:
    """Limitador em memória com janela deslizante, expiração automática (TTL) e teto de chaves."""

    def __init__(
        self,
        *,
        max_attempts: int = DEFAULT_LOGIN_MAX_ATTEMPTS,
        window_seconds: float = DEFAULT_LOGIN_WINDOW_SECONDS,
        max_keys: int = DEFAULT_RATE_LIMIT_MAX_KEYS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds
        self._max_keys = max_keys
        self._clock = clock
        self._buckets: OrderedDict[str, list[float]] = OrderedDict()
        self._lock = Lock()

    def verificar_e_registrar(self, chave: str) -> None:
        """Registra tentativa para a chave ou levanta LimiteDeRequisicoesError (429)."""
        agora = self._clock()
        limite_inferior = agora - self._window_seconds

        with self._lock:
            self._expirar_chaves_antigas(limite_inferior)

            historico = self._buckets.get(chave)
            if historico is not None:
                historico_ativo = [ts for ts in historico if ts > limite_inferior]
                if len(historico_ativo) >= self._max_attempts:
                    self._buckets[chave] = historico_ativo
                    self._buckets.move_to_end(chave)
                    restante = max(1, math.ceil(historico_ativo[0] + self._window_seconds - agora))
                    raise LimiteDeRequisicoesError(retry_after_seconds=restante)
                historico_ativo.append(agora)
                self._buckets[chave] = historico_ativo
                self._buckets.move_to_end(chave)
                return

            if len(self._buckets) >= self._max_keys:
                self._buckets.popitem(last=False)

            self._buckets[chave] = [agora]

    def limpar(self) -> None:
        """Remove todos os buckets ativos (utilizado para isolamento entre testes)."""
        with self._lock:
            self._buckets.clear()

    @property
    def total_chaves_ativas(self) -> int:
        with self._lock:
            return len(self._buckets)

    def _expirar_chaves_antigas(self, limite_inferior: float) -> None:
        chaves_expiradas: list[str] = []
        for chave, timestamps in self._buckets.items():
            ativos = [ts for ts in timestamps if ts > limite_inferior]
            if ativos:
                self._buckets[chave] = ativos
            else:
                chaves_expiradas.append(chave)
        for chave in chaves_expiradas:
            del self._buckets[chave]


login_rate_limiter = SlidingWindowRateLimiter()
password_change_rate_limiter = SlidingWindowRateLimiter()
