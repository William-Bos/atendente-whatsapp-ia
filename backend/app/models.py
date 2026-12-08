from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.dominio.estados import EstadoConversa
from app.dominio.leads import StatusLead


class Faq(Base):
    """Pergunta frequente da loja: é a base de conhecimento que a IA usa para responder."""

    __tablename__ = "faq"

    id: Mapped[int] = mapped_column(primary_key=True)
    pergunta: Mapped[str] = mapped_column(String(200))
    resposta: Mapped[str] = mapped_column(Text)
    palavras_chave: Mapped[list[str]] = mapped_column(JSON, default=list)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)


class Lead(Base):
    __tablename__ = "lead"

    id: Mapped[int] = mapped_column(primary_key=True)
    telefone: Mapped[str] = mapped_column(String(20), unique=True)
    nome: Mapped[str | None] = mapped_column(String(120))
    interesse: Mapped[str | None] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(20), default=StatusLead.NOVO)
    observacao: Mapped[str | None] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Conversa(Base):
    __tablename__ = "conversa"

    id: Mapped[int] = mapped_column(primary_key=True)
    telefone: Mapped[str] = mapped_column(String(20), unique=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("lead.id"))
    estado: Mapped[str] = mapped_column(String(20), default=EstadoConversa.BOT)
    atendente: Mapped[str | None] = mapped_column(String(60))
    motivo_fila: Mapped[str | None] = mapped_column(String(40))
    entrou_fila_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    tentativas_sem_resposta: Mapped[int] = mapped_column(Integer, default=0)
    nao_lidas: Mapped[int] = mapped_column(Integer, default=0)
    ultima_mensagem_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    lead: Mapped[Lead] = relationship(lazy="joined")


class Mensagem(Base):
    __tablename__ = "mensagem"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversa_id: Mapped[int] = mapped_column(ForeignKey("conversa.id", ondelete="CASCADE"), index=True)
    autor: Mapped[str] = mapped_column(String(20))
    nome_autor: Mapped[str | None] = mapped_column(String(60))
    tipo: Mapped[str] = mapped_column(String(20), default="texto")  # texto | botoes | lista
    texto: Mapped[str] = mapped_column(Text)
    opcoes: Mapped[list[dict] | None] = mapped_column(JSON)
    origem_resposta: Mapped[str | None] = mapped_column(String(20))  # groq | simulado | regra
    fontes: Mapped[list[str] | None] = mapped_column(JSON)  # títulos usados pela IA para responder
    referencias: Mapped[dict | None] = mapped_column(JSON)  # {"faqId": 1, "documentoIds": [2]}
    modelo: Mapped[str | None] = mapped_column(String(60))  # modelo da Groq que respondeu
    memoria_id: Mapped[int | None] = mapped_column(Integer)  # resposta reaproveitada da memória
    avaliacao: Mapped[str | None] = mapped_column(String(10))  # CERTA | ERRADA
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class EventoConversa(Base):
    """Histórico de transições da máquina de estados (base das métricas de fila)."""

    __tablename__ = "evento_conversa"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversa_id: Mapped[int] = mapped_column(ForeignKey("conversa.id", ondelete="CASCADE"), index=True)
    de: Mapped[str] = mapped_column(String(20))
    para: Mapped[str] = mapped_column(String(20))
    motivo: Mapped[str] = mapped_column(String(40))
    atendente: Mapped[str | None] = mapped_column(String(60))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Documento(Base):
    """Material de treinamento da IA (catálogo, políticas, manual), dividido em trechos para busca."""

    __tablename__ = "documento"

    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(150))
    conteudo: Mapped[str] = mapped_column(Text)
    nome_arquivo: Mapped[str | None] = mapped_column(String(200))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    trechos: Mapped[list["Trecho"]] = relationship(order_by="Trecho.ordem", cascade="all, delete-orphan")


class Trecho(Base):
    __tablename__ = "trecho"

    id: Mapped[int] = mapped_column(primary_key=True)
    documento_id: Mapped[int] = mapped_column(ForeignKey("documento.id", ondelete="CASCADE"), index=True)
    ordem: Mapped[int] = mapped_column(Integer)
    texto: Mapped[str] = mapped_column(Text)
    busca = mapped_column(TSVECTOR)


class PerguntaPendente(Base):
    """Pergunta que a IA não soube responder: vira tarefa de treinamento no painel."""

    __tablename__ = "pergunta_pendente"

    id: Mapped[int] = mapped_column(primary_key=True)
    texto: Mapped[str] = mapped_column(Text)
    telefone: Mapped[str] = mapped_column(String(20))
    motivo: Mapped[str] = mapped_column(String(20), default="SEM_RESPOSTA")  # ou RESPOSTA_ERRADA
    resposta_errada: Mapped[str | None] = mapped_column(Text)
    resolvida: Mapped[bool] = mapped_column(Boolean, default=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class MemoriaResposta(Base):
    """Resposta aprovada por uma pessoa. Pergunta parecida reaproveita a resposta sem chamar a IA.

    Fica ligada às fontes (pergunta frequente e documentos): se a fonte muda, a memória vence.
    """

    __tablename__ = "memoria_resposta"

    id: Mapped[int] = mapped_column(primary_key=True)
    pergunta: Mapped[str] = mapped_column(Text)
    chave: Mapped[str] = mapped_column(Text)  # palavras importantes da pergunta, para comparar
    resposta: Mapped[str] = mapped_column(Text)
    fontes: Mapped[list[str]] = mapped_column(JSON, default=list)
    faq_id: Mapped[int | None] = mapped_column(Integer)
    documento_ids: Mapped[list[int]] = mapped_column(JSON, default=list)
    origem: Mapped[str] = mapped_column(String(20))  # aprovada (resposta da IA) | corrigida (escrita por humano)
    modelo: Mapped[str | None] = mapped_column(String(60))
    aprovada_por: Mapped[str | None] = mapped_column(String(60))
    usos: Mapped[int] = mapped_column(Integer, default=0)
    ativa: Mapped[bool] = mapped_column(Boolean, default=True)
    motivo_inativa: Mapped[str | None] = mapped_column(String(120))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    usada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class RodadaProva(Base):
    """Resultado de uma prova de qualidade: as perguntas da memória respondidas por cada modelo."""

    __tablename__ = "rodada_prova"

    id: Mapped[int] = mapped_column(primary_key=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resultado: Mapped[dict] = mapped_column(JSON)


class Negocio(Base):
    """Perfil do negócio (linha única): nome, horário, atendentes, interesses, tom de voz."""

    __tablename__ = "negocio"

    id: Mapped[int] = mapped_column(primary_key=True)
    modelo: Mapped[str] = mapped_column(String(30))  # modelo pronto de origem ou "personalizado"
    dados: Mapped[dict] = mapped_column(JSON)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
