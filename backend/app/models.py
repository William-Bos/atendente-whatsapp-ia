from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text, func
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
