"""Saída de mensagens para o WhatsApp.

O atendimento só conhece a interface `MensageiroWhatsApp`. Nesta demonstração a
implementação é `MensageiroSimulado`, que grava a mensagem no banco para o
simulador mostrar. Para produção bastaria uma `MensageiroCloudApi` chamando a
API oficial da Meta, sem mexer no atendimento.
"""

from collections.abc import Callable
from datetime import datetime
from typing import Protocol

from sqlalchemy.orm import Session

from app.dominio.mensagens import AutorMensagem
from app.models import Conversa, Mensagem


class MensageiroWhatsApp(Protocol):
    def enviar_texto(self, conversa: Conversa, texto: str, *, autor: AutorMensagem = ...,
                     nome_autor: str | None = None, origem: str | None = None,
                     fontes: list[str] | None = None, referencias: dict | None = None,
                     modelo: str | None = None, memoria_id: int | None = None) -> Mensagem: ...

    def enviar_botoes(self, conversa: Conversa, texto: str, opcoes: list[dict]) -> Mensagem: ...

    def enviar_lista(self, conversa: Conversa, texto: str, opcoes: list[dict]) -> Mensagem: ...


class MensageiroSimulado:
    def __init__(self, sessao: Session, relogio: Callable[[], datetime]):
        self.sessao = sessao
        self.relogio = relogio

    def _gravar(self, conversa: Conversa, **campos) -> Mensagem:
        mensagem = Mensagem(conversa_id=conversa.id, criado_em=self.relogio(), **campos)
        self.sessao.add(mensagem)
        conversa.ultima_mensagem_em = mensagem.criado_em
        self.sessao.flush()
        return mensagem

    def enviar_texto(self, conversa, texto, *, autor=AutorMensagem.BOT, nome_autor=None, origem=None, fontes=None,
                     referencias=None, modelo=None, memoria_id=None):
        return self._gravar(conversa, autor=autor, nome_autor=nome_autor, tipo="texto", texto=texto,
                            origem_resposta=origem, fontes=fontes, referencias=referencias, modelo=modelo,
                            memoria_id=memoria_id)

    def enviar_botoes(self, conversa, texto, opcoes):
        if not 1 <= len(opcoes) <= 3:
            raise ValueError("O WhatsApp aceita de 1 a 3 botões.")
        return self._gravar(conversa, autor=AutorMensagem.BOT, tipo="botoes", texto=texto, opcoes=opcoes,
                            origem_resposta="regra")

    def enviar_lista(self, conversa, texto, opcoes):
        if not 1 <= len(opcoes) <= 10:
            raise ValueError("O WhatsApp aceita de 1 a 10 itens na lista.")
        return self._gravar(conversa, autor=AutorMensagem.BOT, tipo="lista", texto=texto, opcoes=opcoes,
                            origem_resposta="regra")
