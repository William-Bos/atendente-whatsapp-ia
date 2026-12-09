"""Métricas do painel, calculadas a partir de leads, conversas e do histórico de transições."""

from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.dominio.estados import EstadoConversa as E
from app.dominio.estados import MotivoTransicao as M
from app.dominio.leads import StatusLead
from app.dominio.mensagens import AutorMensagem
from app.models import Conversa, EventoConversa, Lead, Mensagem
from app.servicos import negocio


def calcular_metricas(sessao: Session, agora: datetime, fuso: str, dias: int = 7) -> dict:
    tz = ZoneInfo(fuso)
    rotulos = negocio.carregar(sessao).rotulos
    leads = sessao.scalars(select(Lead)).all()
    eventos = sessao.scalars(select(EventoConversa).order_by(EventoConversa.conversa_id, EventoConversa.id)).all()
    estados = Counter(sessao.scalars(select(Conversa.estado)).all())
    total_conversas = sum(estados.values())

    por_status = Counter(lead.status for lead in leads)
    por_interesse = Counter(lead.interesse or "nao_informado" for lead in leads)

    hoje = agora.astimezone(tz).date()
    por_dia = Counter(lead.criado_em.astimezone(tz).date() for lead in leads)
    serie = [
        {"dia": (hoje - timedelta(days=i)).isoformat(), "leads": por_dia.get(hoje - timedelta(days=i), 0)}
        for i in reversed(range(dias))
    ]

    # Uma conversa foi "resolvida pela IA" se nunca precisou de fila nem de atendente.
    com_humano = {e.conversa_id for e in eventos if e.para in (E.FILA, E.HUMANO)}
    transferencias = Counter(e.motivo for e in eventos if e.para == E.FILA and e.de == E.BOT)

    # Espera = do momento em que entrou na fila até um atendente assumir.
    esperas: list[float] = []
    entrada_fila: dict[int, datetime] = {}
    for e in eventos:
        if e.para == E.FILA:
            if e.de == E.FILA:  # trocou de fila: a espera continua contando
                entrada_fila.setdefault(e.conversa_id, e.criado_em)
            else:
                entrada_fila[e.conversa_id] = e.criado_em
        elif e.de == E.FILA:
            inicio = entrada_fila.pop(e.conversa_id, None)
            if inicio and e.motivo in (M.ATENDENTE_ASSUMIU, M.DISTRIBUIDA, M.TRANSFERIDA_ATENDENTE):
                esperas.append((e.criado_em - inicio).total_seconds())

    origens = dict(
        sessao.execute(
            select(Mensagem.origem_resposta, func.count())
            .where(Mensagem.autor == AutorMensagem.BOT, Mensagem.origem_resposta.in_(["groq", "simulado", "memoria"]))
            .group_by(Mensagem.origem_resposta)
        ).all()
    )

    total_leads = len(leads)
    convertidos = por_status.get(StatusLead.CONVERTIDO, 0)
    return {
        "totalLeads": total_leads,
        "leadsHoje": por_dia.get(hoje, 0),
        "taxaConversao": round(convertidos / total_leads, 4) if total_leads else 0.0,
        "leadsPorStatus": {s.value: por_status.get(s, 0) for s in StatusLead},
        "leadsPorInteresse": [
            {"interesse": codigo, "rotulo": rotulos.get(codigo, "Não informado"), "leads": qtd}
            for codigo, qtd in por_interesse.most_common()
        ],
        "leadsPorDia": serie,
        "totalConversas": total_conversas,
        "resolvidasPelaIa": total_conversas - len(com_humano),
        "taxaResolucaoIa": round((total_conversas - len(com_humano)) / total_conversas, 4) if total_conversas else 0.0,
        "transferenciasPorMotivo": {
            M.CLIENTE_PEDIU_HUMANO.value: transferencias.get(M.CLIENTE_PEDIU_HUMANO, 0),
            M.IA_SEM_RESPOSTA.value: transferencias.get(M.IA_SEM_RESPOSTA, 0),
        },
        "tempoMedioEsperaSegundos": round(sum(esperas) / len(esperas)) if esperas else None,
        "naFilaAgora": estados.get(E.FILA, 0),
        "emAtendimentoAgora": estados.get(E.HUMANO, 0),
        "respostasPorOrigem": origens,
    }
