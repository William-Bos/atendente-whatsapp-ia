"""Prova de qualidade: as perguntas da memória (respostas aprovadas por pessoas) viram gabarito.

Cada modelo responde todas as perguntas, sem memória e sem reserva, e ganha nota pelo quanto
a resposta dele cobre os fatos da resposta aprovada (números e palavras importantes). Serve
para escolher o modelo e para ver se uma mudança na base de conhecimento piorou alguma resposta.
"""

import re
import time
from collections.abc import Callable
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Configuracoes
from app.dominio.negocio import dados_para_ia
from app.ia.base import ContextoIA, ErroProvedorIA, FaqContexto, Intencao, ProvedorIA, TrechoContexto
from app.ia.texto import normalizar
from app.models import Faq, MemoriaResposta, RodadaProva
from app.servicos import negocio
from app.servicos.conhecimento import buscar_trechos, termos_relevantes

NOTA_PARA_ACERTO = 0.6
MAX_PERGUNTAS = 20


def fatos(texto: str) -> set[str]:
    """Números ("30", "1.800", "12x") e radicais simples das palavras importantes."""
    numeros = {n.replace(".", "").replace(",", "") for n in re.findall(r"\d+(?:[.,]\d+)*", texto)}
    palavras = {p[:5] for p in termos_relevantes(texto) if len(p) > 3 and not p.isdigit()}
    return numeros | palavras


def nota(esperada: str, obtida: str) -> float:
    """Fração dos fatos da resposta aprovada que aparecem na resposta do modelo."""
    gabarito = fatos(esperada)
    if not gabarito:
        return 1.0
    obtidos = fatos(obtida) | {p[:5] for p in normalizar(obtida).split()}
    return round(len(gabarito & obtidos) / len(gabarito), 2)


def _contexto(sessao: Session, cfg: Configuracoes, pergunta: str, faqs: list[FaqContexto]) -> ContextoIA:
    trechos = [
        TrechoContexto(t.id, t.documento, t.texto, t.cobertura, t.termos_encontrados, t.documento_id)
        for t in buscar_trechos(sessao, pergunta)
    ]
    perfil = dados_para_ia(negocio.carregar(sessao))
    return ContextoIA(mensagem=pergunta, faqs=faqs, trechos=trechos, **perfil)


def rodar(sessao: Session, cfg: Configuracoes, provedores: list[tuple[str, ProvedorIA]],
          relogio: Callable[[], datetime]) -> RodadaProva:
    casos = sessao.scalars(
        select(MemoriaResposta).where(MemoriaResposta.ativa.is_(True)).order_by(MemoriaResposta.id).limit(MAX_PERGUNTAS)
    ).all()
    faqs = [
        FaqContexto(f.id, f.pergunta, f.resposta, f.palavras_chave)
        for f in sessao.scalars(select(Faq).where(Faq.ativo.is_(True)).order_by(Faq.id))
    ]
    contextos = {caso.id: _contexto(sessao, cfg, caso.pergunta, faqs) for caso in casos}

    modelos = []
    for nome, provedor in provedores:
        respostas, acertos, tempos, tokens = [], 0, [], []
        for caso in casos:
            inicio = time.perf_counter()
            try:
                r = provedor.responder(contextos[caso.id])
                texto, erro = r.texto, None
                n = nota(caso.resposta, r.texto) if r.intencao == Intencao.RESPONDER else 0.0
                if r.tokens:
                    tokens.append(r.tokens)
            except ErroProvedorIA as falha:
                texto, erro, n = "", str(falha), 0.0
            tempos.append(time.perf_counter() - inicio)
            acertou = n >= NOTA_PARA_ACERTO
            acertos += acertou
            respostas.append({"memoriaId": caso.id, "resposta": texto, "nota": n, "acertou": acertou, "erro": erro})
        modelos.append({
            "modelo": nome,
            "acertos": acertos,
            "total": len(casos),
            "taxaAcerto": round(acertos / len(casos), 4) if casos else 0.0,
            "tempoMedioMs": round(1000 * sum(tempos) / len(tempos)) if tempos else None,
            "tokensMedios": round(sum(tokens) / len(tokens)) if tokens else None,
            "respostas": respostas,
        })

    modelos.sort(key=lambda m: (-m["taxaAcerto"], m["tempoMedioMs"] or 0))
    rodada = RodadaProva(
        criado_em=relogio(),
        resultado={
            "perguntas": [{"memoriaId": c.id, "pergunta": c.pergunta, "esperada": c.resposta} for c in casos],
            "modelos": modelos,
            "notaParaAcerto": NOTA_PARA_ACERTO,
        },
    )
    sessao.add(rodada)
    sessao.commit()
    return rodada
