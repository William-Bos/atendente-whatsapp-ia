"""Contrato entre o atendimento e o provedor de IA.

O atendimento não sabe se quem responde é a Groq ou o simulador: ele manda o
contexto e recebe uma `RespostaIA` já estruturada (intenção + texto + dados do lead).
"""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol


class Intencao(StrEnum):
    SAUDACAO = "saudacao"
    RESPONDER = "responder"  # a IA sabe a resposta (veio da base de conhecimento)
    HUMANO = "humano"  # o cliente quer falar com uma pessoa
    NAO_SEI = "nao_sei"  # a pergunta não está na base de conhecimento
    DESPEDIDA = "despedida"
    AGENDAR = "agendar"  # o cliente quer marcar horário (só com a agenda online ligada)


@dataclass(frozen=True)
class FaqContexto:
    id: int
    pergunta: str
    resposta: str
    palavras_chave: list[str]


@dataclass(frozen=True)
class TrechoContexto:
    """Trecho de documento de treinamento achado pela busca para esta pergunta."""

    id: int
    documento: str
    texto: str
    cobertura: float  # fração das palavras importantes da pergunta presentes no trecho
    termos_encontrados: int = 1
    documento_id: int | None = None


@dataclass(frozen=True)
class TrocaMensagem:
    autor: str  # "cliente" ou "loja"
    texto: str


@dataclass(frozen=True)
class ContextoIA:
    nome_loja: str
    mensagem: str
    faqs: list[FaqContexto]
    interesses: dict[str, str]
    historico: list[TrocaMensagem] = field(default_factory=list)
    nome_cliente: str | None = None
    trechos: list[TrechoContexto] = field(default_factory=list)
    # Perfil do negócio (vem das configurações)
    segmento: str = ""
    tom_de_voz: str = ""
    sinonimos: dict[str, tuple[str, ...]] = field(default_factory=dict)  # palavras de cada interesse
    resposta_interesse: str = "Anotei seu interesse em *{interesse}*! Em que mais posso ajudar?"
    agendamento_online: bool = False
    orientacoes: list[str] = field(default_factory=list)  # regras da equipe que a IA segue sempre


@dataclass(frozen=True)
class RespostaIA:
    intencao: Intencao
    texto: str
    faq_id: int | None = None
    interesse: str | None = None  # código de um interesse do negócio
    nome: str | None = None
    origem: str = "simulado"
    fontes: tuple[str, ...] = ()  # de onde veio a resposta (pergunta frequente ou documento)
    documento_ids: tuple[int, ...] = ()
    modelo: str | None = None  # modelo da Groq que respondeu
    tokens: int | None = None  # tokens gastos na chamada (informado pela Groq)


class ErroProvedorIA(Exception):
    """Falha ao falar com o provedor (rede, timeout, resposta fora do formato)."""


class ProvedorIA(Protocol):
    nome: str

    def responder(self, contexto: ContextoIA) -> RespostaIA: ...
