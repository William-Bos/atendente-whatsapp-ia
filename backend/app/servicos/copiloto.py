"""Copiloto da equipe: resumo da conversa, sugestão de resposta e sugestões de conteúdo.

Como nos produtos grandes (Intercom Copilot, Zendesk Agent Assist), a IA ajuda quem atende sem falar
com o paciente: o atendente revisa e decide se envia. Sem Groq (ou se ela falhar), o resumo é montado
por regras a partir dos dados da conversa, então o recurso nunca fica fora do ar.
"""

import logging
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dominio.estados import EstadoConversa as E
from app.dominio.mensagens import AutorMensagem
from app.ia.base import ErroProvedorIA, TrocaMensagem
from app.models import Agendamento, Conversa, Mensagem, PerguntaPendente
from app.servicos import agenda

log = logging.getLogger(__name__)

PEDIDOS_DE_HUMANO = ("atendente", "humano", "pessoa", "falar com")


def mensagens(sessao: Session, conversa_id: int) -> list[Mensagem]:
    return sessao.scalars(select(Mensagem).where(Mensagem.conversa_id == conversa_id).order_by(Mensagem.id)).all()


def historico_para_ia(lista: list[Mensagem], limite: int = 30) -> list[TrocaMensagem]:
    trocas = []
    for m in lista:
        if m.autor == AutorMensagem.CLIENTE:
            trocas.append(TrocaMensagem("cliente", m.texto))
        elif m.autor in (AutorMensagem.BOT, AutorMensagem.ATENDENTE) and m.origem_resposta != "apresentacao":
            trocas.append(TrocaMensagem("loja", m.texto))
        elif m.autor == AutorMensagem.NOTA:
            trocas.append(TrocaMensagem("nota", m.texto))
    return trocas[-limite:]


def perguntas_do_paciente(lista: list[Mensagem], quantas: int = 3) -> list[str]:
    """O que o paciente escreveu de relevante (sem botões tocados, cumprimentos e pedidos de atendente)."""
    titulos = {o["titulo"] for m in lista for o in (m.opcoes or [])}
    textos = []
    for m in lista:
        texto = m.texto.strip()
        if m.autor != AutorMensagem.CLIENTE or texto in titulos or ("?" not in texto and len(texto) < 25):
            continue
        if any(p in texto.lower() for p in PEDIDOS_DE_HUMANO) and "?" not in texto:
            continue
        textos.append(texto)
    return textos[-quantas:]


def resumo_por_regras(sessao: Session, conversa: Conversa, lista: list[Mensagem], agora: datetime,
                      rotulos: dict[str, str], fuso: str) -> str:
    lead = conversa.lead
    linhas = []
    quem = lead.nome or "Paciente sem nome"
    procura = rotulos.get(lead.interesse or "")
    linhas.append(f"{quem}{f' procura {procura}' if procura else ''}.")
    perguntas = perguntas_do_paciente(lista)
    if perguntas:
        linhas.append("Perguntou: " + "; ".join(f"“{p}”" for p in perguntas) + ".")
    if conversa.estado == E.FILA and conversa.fila:
        minutos = int((agora - conversa.entrou_fila_em).total_seconds() // 60) if conversa.entrou_fila_em else 0
        linhas.append(f"Está esperando na fila {conversa.fila.nome} há {minutos} min.")
    elif conversa.estado == E.HUMANO and conversa.atendente:
        fila = f" ({conversa.fila.nome})" if conversa.fila else ""
        linhas.append(f"Em atendimento com {conversa.atendente.nome}{fila}.")
    elif conversa.estado == E.BOT:
        linhas.append("Ainda com a assistente virtual.")
    marcadas = sessao.scalars(
        select(Agendamento).where(Agendamento.lead_id == lead.id, Agendamento.status == "AGENDADO",
                                  Agendamento.inicio >= agora).order_by(Agendamento.inicio)
    ).all()
    if marcadas:
        linhas.append(f"Consulta marcada: {marcadas[0].servico}, {agenda.rotulo_curto(marcadas[0].inicio, fuso)}.")
    if conversa.etiquetas:
        linhas.append("Etiquetas: " + ", ".join(e.nome for e in conversa.etiquetas) + ".")
    notas = [m.texto for m in lista if m.autor == AutorMensagem.NOTA]
    if notas:
        linhas.append(f"Última nota da equipe: “{notas[-1]}”")
    return "\n".join(linhas)


def resumir(ia, sessao: Session, conversa: Conversa, agora: datetime, rotulos: dict[str, str], fuso: str,
            nome_loja: str) -> dict:
    lista = mensagens(sessao, conversa.id)
    resumidor = getattr(ia, "resumir", None)
    if resumidor is not None:
        try:
            return {"texto": resumidor(historico_para_ia(lista), nome_loja), "origem": "groq"}
        except ErroProvedorIA as erro:
            log.warning("Resumo pela IA falhou, usando regras: %s", erro)
    return {"texto": resumo_por_regras(sessao, conversa, lista, agora, rotulos, fuso), "origem": "regras"}


def ultima_pergunta(lista: list[Mensagem]) -> str | None:
    """A última dúvida do paciente (respostas curtas como "Quinta às 9h" não contam)."""
    perguntas = perguntas_do_paciente(lista, 1)
    if perguntas:
        return perguntas[0]
    return next((m.texto for m in reversed(lista) if m.autor == AutorMensagem.CLIENTE), None)


def resposta_da_equipe(sessao: Session, pendente: PerguntaPendente) -> tuple[str, str] | None:
    """Sugestão de conteúdo: o que a equipe respondeu ao paciente depois que a IA não soube.

    Pega a primeira mensagem de uma pessoa da equipe depois da pergunta (sem a apresentação automática).
    """
    if pendente.motivo != "SEM_RESPOSTA" or pendente.telefone == "teste":
        return None
    conversa = sessao.scalar(select(Conversa).where(Conversa.telefone == pendente.telefone))
    if conversa is None:
        return None
    resposta = sessao.scalars(
        select(Mensagem).where(
            Mensagem.conversa_id == conversa.id, Mensagem.autor == AutorMensagem.ATENDENTE,
            Mensagem.criado_em >= pendente.criado_em,
            (Mensagem.origem_resposta.is_(None)) | (Mensagem.origem_resposta != "apresentacao"),
        ).order_by(Mensagem.id).limit(1)
    ).first()
    if resposta is None:
        return None
    return resposta.texto, resposta.nome_autor or "Equipe"
