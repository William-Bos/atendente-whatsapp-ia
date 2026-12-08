"""Base de conhecimento: as perguntas frequentes que a IA pode responder."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.dependencias import SessaoDep
from app.models import Faq
from app.schemas import FaqIn, FaqOut
from app.servicos import memoria

rotas = APIRouter(prefix="/api/faqs", tags=["base de conhecimento"])


def _limpar_chaves(chaves: list[str]) -> list[str]:
    vistas: list[str] = []
    for chave in (c.strip().lower() for c in chaves):
        if chave and chave not in vistas:
            vistas.append(chave)
    return vistas


@rotas.get("", response_model=list[FaqOut])
def listar(sessao: SessaoDep):
    return sessao.scalars(select(Faq).order_by(Faq.id)).all()


@rotas.post("", response_model=FaqOut, status_code=201)
def criar(corpo: FaqIn, sessao: SessaoDep):
    faq = Faq(**corpo.model_dump())
    faq.palavras_chave = _limpar_chaves(corpo.palavras_chave)
    sessao.add(faq)
    sessao.commit()
    return faq


@rotas.put("/{faq_id}", response_model=FaqOut)
def atualizar(faq_id: int, corpo: FaqIn, sessao: SessaoDep):
    faq = sessao.get(Faq, faq_id)
    if faq is None:
        raise HTTPException(404, "Pergunta não encontrada.")
    faq.pergunta, faq.resposta, faq.ativo = corpo.pergunta, corpo.resposta, corpo.ativo
    faq.palavras_chave = _limpar_chaves(corpo.palavras_chave)
    memoria.invalidar_por_fonte(sessao, faq_id=faq.id, motivo=f"Pergunta frequente editada: {faq.pergunta}")
    sessao.commit()
    return faq


@rotas.delete("/{faq_id}", status_code=204)
def remover(faq_id: int, sessao: SessaoDep):
    faq = sessao.get(Faq, faq_id)
    if faq is None:
        raise HTTPException(404, "Pergunta não encontrada.")
    memoria.invalidar_por_fonte(sessao, faq_id=faq.id, motivo=f"Pergunta frequente removida: {faq.pergunta}")
    sessao.delete(faq)
    sessao.commit()
