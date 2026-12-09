"""Desempenho da IA: o que a assistente resolveu sozinha, por que passou para a equipe e o que falta ensinar.

É o "ciclo de melhoria" dos produtos grandes (Intercom Fin, Zendesk AI): medir a resolução, ver os
motivos de transferência e transformar as respostas da equipe em conteúdo novo.
"""

from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.dominio.estados import EstadoConversa as E
from app.dominio.estados import MotivoTransicao as M
from app.dominio.mensagens import AutorMensagem
from app.models import Agendamento, EventoConversa, Mensagem, Orientacao, PerguntaPendente
from app.servicos import copiloto

ORIGENS_IA = ("groq", "simulado", "memoria")
POR_IA = "Assistente virtual"


def calcular(sessao: Session, agora: datetime, fuso: str, dias: int = 7) -> dict:
    tz = ZoneInfo(fuso)
    hoje = agora.astimezone(tz).date()
    inicio = datetime.combine(hoje - timedelta(days=dias - 1), datetime.min.time(), tzinfo=tz)

    # Conversa do período = teve mensagem do paciente no período; o dia é o da primeira mensagem dele.
    primeiras = dict(sessao.execute(
        select(Mensagem.conversa_id, func.min(Mensagem.criado_em))
        .where(Mensagem.autor == AutorMensagem.CLIENTE, Mensagem.criado_em >= inicio)
        .group_by(Mensagem.conversa_id)
    ).all())
    eventos = sessao.scalars(
        select(EventoConversa).where(EventoConversa.conversa_id.in_(primeiras), EventoConversa.criado_em >= inicio)
    ).all() if primeiras else []
    com_equipe = {e.conversa_id for e in eventos if e.para in (E.FILA, E.HUMANO)}
    motivos = Counter(e.motivo for e in eventos if e.de == E.BOT and e.para == E.FILA)

    por_dia = []
    for i in reversed(range(dias)):
        dia = hoje - timedelta(days=i)
        do_dia = [c for c, quando in primeiras.items() if quando.astimezone(tz).date() == dia]
        resolvidas = sum(1 for c in do_dia if c not in com_equipe)
        por_dia.append({"dia": dia.isoformat(), "resolvidas": resolvidas, "comEquipe": len(do_dia) - resolvidas})

    respostas = sessao.scalars(
        select(Mensagem).where(Mensagem.autor == AutorMensagem.BOT, Mensagem.origem_resposta.in_(ORIGENS_IA),
                               Mensagem.criado_em >= inicio)
    ).all()
    avaliacoes = Counter(m.avaliacao for m in respostas if m.avaliacao)
    conteudos = Counter(fonte for m in respostas for fonte in (m.fontes or []))

    consultas = sessao.scalars(select(Agendamento).where(Agendamento.criado_em >= inicio)).all()
    pendentes = sessao.scalars(select(PerguntaPendente).where(PerguntaPendente.resolvida.is_(False))).all()
    regras = sessao.scalars(select(Orientacao).where(Orientacao.ativa.is_(True)).order_by(Orientacao.usos.desc())).all()

    total = len(primeiras)
    resolvidas = total - len(com_equipe & set(primeiras))
    certas, erradas = avaliacoes.get("CERTA", 0), avaliacoes.get("ERRADA", 0)
    return {
        "dias": dias,
        "conversas": total,
        "resolvidasPelaIa": resolvidas,
        "taxaResolucao": round(resolvidas / total, 4) if total else 0.0,
        "passaramParaEquipe": {
            "pacientePediu": motivos.get(M.CLIENTE_PEDIU_HUMANO, 0),
            "iaNaoSoube": motivos.get(M.IA_SEM_RESPOSTA, 0),
            "orientacao": motivos.get(M.ENCAMINHADA_PELA_IA, 0),
        },
        "respostasIa": len(respostas),
        "respostasDaMemoria": sum(1 for m in respostas if m.origem_resposta == "memoria"),
        "avaliacoes": {"certas": certas, "erradas": erradas,
                       "taxaAcerto": round(certas / (certas + erradas), 4) if certas + erradas else None},
        "consultasPelaIa": sum(1 for c in consultas if c.criado_por == POR_IA),
        "consultasTotal": len(consultas),
        "conteudosMaisUsados": [{"fonte": f, "usos": n} for f, n in conteudos.most_common(6)],
        "orientacoes": [{"titulo": r.titulo, "usos": r.usos, "fila": r.fila.nome if r.fila else None} for r in regras],
        "semResposta": len(pendentes),
        "comSugestao": sum(1 for p in pendentes if copiloto.resposta_da_equipe(sessao, p)),
        "porDia": por_dia,
    }
