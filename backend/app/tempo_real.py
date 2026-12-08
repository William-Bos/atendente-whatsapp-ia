"""Distribui eventos (mensagem nova, conversa mudou de estado) para o painel e o simulador.

Os serviços rodam em threads (rotas síncronas do FastAPI) e os WebSockets rodam no
event loop. `publicar` pode ser chamado de qualquer thread: ele agenda a entrega no
loop com `call_soon_threadsafe`.
"""

import asyncio
from typing import Any


class CentralTempoReal:
    def __init__(self) -> None:
        self._filas: set[asyncio.Queue] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def iniciar(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def inscrever(self) -> asyncio.Queue:
        fila: asyncio.Queue = asyncio.Queue(maxsize=500)
        self._filas.add(fila)
        if self._loop is None:
            self._loop = asyncio.get_running_loop()
        return fila

    def cancelar(self, fila: asyncio.Queue) -> None:
        self._filas.discard(fila)

    @property
    def conectados(self) -> int:
        return len(self._filas)

    def publicar(self, evento: dict[str, Any]) -> None:
        if self._loop is None or self._loop.is_closed():
            return
        self._loop.call_soon_threadsafe(self._entregar, evento)

    def _entregar(self, evento: dict[str, Any]) -> None:
        for fila in list(self._filas):
            if fila.full():  # cliente lento: descarta o mais antigo para não travar ninguém
                fila.get_nowait()
            fila.put_nowait(evento)


central = CentralTempoReal()
