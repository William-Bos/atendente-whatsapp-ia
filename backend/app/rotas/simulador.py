"""Simulador de WhatsApp: faz o papel do webhook da Meta (o celular do cliente) para testar sem número real."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select

from app.dependencias import AtendimentoDep, SessaoDep
from app.models import Conversa, Lead, Mensagem
from app.rotas.conversas import montar_detalhe
from app.schemas import ConversaDetalhe, MensagemClienteIn, MensagemOut
from app.tempo_real import central

rotas = APIRouter(prefix="/api/simulador", tags=["simulador"])


@rotas.post("/mensagens", response_model=list[MensagemOut])
def receber_mensagem(corpo: MensagemClienteIn, atendimento: AtendimentoDep):
    """Mensagem que o cliente mandou. Devolve o que o bot respondeu (pode ser lista vazia)."""
    return atendimento.receber_do_cliente(corpo.telefone, corpo.texto, corpo.opcao_id, corpo.nome)


@rotas.get("/conversas/{telefone}", response_model=ConversaDetalhe | None)
def conversa_do_telefone(telefone: str, sessao: SessaoDep, atendimento: AtendimentoDep):
    conversa = sessao.scalar(select(Conversa).where(Conversa.telefone == telefone))
    return montar_detalhe(sessao, atendimento, conversa, interno=False) if conversa else None


@rotas.delete("/conversas/{telefone}", status_code=204)
def recomecar(telefone: str, sessao: SessaoDep):
    """Apaga conversa e lead do telefone, para recomeçar a demonstração do zero."""
    conversa = sessao.scalar(select(Conversa).where(Conversa.telefone == telefone))
    if conversa is None:
        raise HTTPException(404, "Conversa não encontrada.")
    sessao.execute(delete(Mensagem).where(Mensagem.conversa_id == conversa.id))
    sessao.delete(conversa)
    sessao.execute(delete(Lead).where(Lead.telefone == telefone))
    sessao.commit()
    central.publicar({"tipo": "conversa_removida", "telefone": telefone, "conversaId": conversa.id})
