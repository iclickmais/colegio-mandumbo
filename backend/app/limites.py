"""Limitador de pedidos simples em memória (janela deslizante)."""
from __future__ import annotations

import time
from collections import defaultdict, deque
from threading import Lock


class Limitador:
    def __init__(self, limite: int, janela_segundos: float) -> None:
        self.limite = limite
        self.janela = janela_segundos
        self._registos: dict[str, deque[float]] = defaultdict(deque)
        self._bloqueio = Lock()

    def permitir(self, chave: str) -> bool:
        agora = time.monotonic()
        with self._bloqueio:
            registos = self._registos[chave]
            while registos and agora - registos[0] > self.janela:
                registos.popleft()
            if len(registos) >= self.limite:
                return False
            registos.append(agora)
            return True

    def limpar(self) -> None:
        with self._bloqueio:
            self._registos.clear()


limite_login = Limitador(limite=8, janela_segundos=300)
limite_formularios = Limitador(limite=10, janela_segundos=600)


def ip_do_pedido(request) -> str:
    """IP real do visitante (a Vercel coloca-o em x-forwarded-for)."""
    encaminhado = request.headers.get("x-forwarded-for", "")
    if encaminhado:
        return encaminhado.split(",")[0].strip()
    return request.headers.get("x-real-ip") or (
        request.client.host if request.client else "desconhecido"
    )
