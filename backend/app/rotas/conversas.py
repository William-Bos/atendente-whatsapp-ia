"""Painel de atendimento: fila, assumir, responder, devolver para a IA e encerrar."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import case, select

from app.dependencias import AtendimentoDep, SessaoDep
from app.dominio.estados import EstadoConversa as E
from app.models import Conversa, EventoConversa, Mensagem
from app.schemas import (
    AtendenteIn,
    AvaliacaoIn,
    ConversaDetalhe,
    ConversaResumo,
    MensagemAtendenteIn,
    MensagemOut,
)
from app.servicos.atendimento import Atendimento

rotas = APIRouter(prefix="/api/conversas", tags=["atendimento"])


def montar_detalhe(sessao, atendimento: Atendimento, conversa: Conversa) -> ConversaDetalhe:
    mensagens = sessao.scalars(
        select(Mensagem).where(Mensagem.conversa_id == conversa.id).order_by(Mensagem.id)
    ).all()
    eventos = sessao.scalars(
        select(EventoConversa).where(EventoConversa.conversa_id == conversa.id).order_by(EventoConversa.id)
    ).all()
    resumo = atendimento.resumo(conversa)
    return ConversaDetalhe(
        **resumo.model_dump(),
        mensagens=[MensagemOut.model_validate(m) for m in mensagens],
        eventos=eventos,
    )


@rotas.get("", response_model=list[ConversaResumo])
def listar(sessao: SessaoDep, atendimento: AtendimentoDep, estado: E | None = None):
    """Fila primeiro (por ordem de chegada), depois em atendimento, com a IA e encerradas."""
    ordem_estado = case({E.FILA: 0, E.HUMANO: 1, E.BOT: 2}, value=Conversa.estado, else_=3)
    consulta = select(Conversa).order_by(
        ordem_estado, Conversa.entrou_fila_em.asc().nulls_last(), Conversa.ultima_mensagem_em.desc().nulls_last()
    )
    if estado:
        consulta = consulta.where(Conversa.estado == estado)
    return [atendimento.resumo(c) for c in sessao.scalars(consulta).all()]


@rotas.get("/{conversa_id}", response_model=ConversaDetalhe)
def detalhar(conversa_id: int, sessao: SessaoDep, atendimento: AtendimentoDep):
    conversa = sessao.get(Conversa, conversa_id)
    if conversa is None:
        raise HTTPException(404, "Conversa não encontrada.")
    return montar_detalhe(sessao, atendimento, conversa)


@rotas.post("/proxima/assumir", response_model=ConversaResumo)
def assumir_proxima(corpo: AtendenteIn, atendimento: AtendimentoDep):
    return atendimento.resumo(atendimento.assumir_proxima(corpo.atendente))


@rotas.post("/{conversa_id}/assumir", response_model=ConversaResumo)
def assumir(conversa_id: int, corpo: AtendenteIn, atendimento: AtendimentoDep):
    return atendimento.resumo(atendimento.assumir(conversa_id, corpo.atendente))


@rotas.post("/{conversa_id}/mensagens", response_model=MensagemOut, status_code=201)
def responder(conversa_id: int, corpo: MensagemAtendenteIn, atendimento: AtendimentoDep):
    return atendimento.responder_como_atendente(conversa_id, corpo.atendente, corpo.texto)


@rotas.post("/{conversa_id}/devolver", response_model=ConversaResumo)
def devolver(conversa_id: int, corpo: AtendenteIn, atendimento: AtendimentoDep):
    return atendimento.resumo(atendimento.devolver_para_ia(conversa_id, corpo.atendente))


@rotas.post("/{conversa_id}/encerrar", response_model=ConversaResumo)
def encerrar(conversa_id: int, corpo: AtendenteIn, atendimento: AtendimentoDep):
    return atendimento.resumo(atendimento.encerrar(conversa_id, corpo.atendente))


@rotas.post("/{conversa_id}/mensagens/{mensagem_id}/avaliar", response_model=MensagemOut)
def avaliar(conversa_id: int, mensagem_id: int, corpo: AvaliacaoIn, atendimento: AtendimentoDep):
    """Certo/errado numa resposta da IA: a certa vira memória, a errada vira pendência (ou a correção vira memória)."""
    mensagem = atendimento.avaliar_resposta(mensagem_id, corpo.avaliacao, corpo.atendente, corpo.correcao)
    if mensagem.conversa_id != conversa_id:
        raise HTTPException(404, "Mensagem não pertence a esta conversa.")
    return mensagem


@rotas.post("/{conversa_id}/lida", response_model=ConversaResumo)
def marcar_lida(conversa_id: int, atendimento: AtendimentoDep):
    return atendimento.resumo(atendimento.marcar_como_lida(conversa_id))
