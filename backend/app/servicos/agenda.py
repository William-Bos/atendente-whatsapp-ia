"""Agenda de consultas: horários livres a partir do expediente e marcação sem conflito.

Cada consulta ocupa um horário cheio (`DURACAO`). Dois pacientes não conseguem o
mesmo horário: além da checagem aqui, o banco tem um índice único parcial
(`uq_agendamento_horario`) que barra a segunda gravação.
"""

from collections.abc import Callable
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.dominio.horario import DIAS
from app.dominio.horario import hora as hora_curta
from app.dominio.negocio import PerfilNegocio
from app.models import Agendamento, Conversa, Lead

DURACAO = timedelta(hours=1)
ANTECEDENCIA = timedelta(hours=2)  # não oferece horário que começa daqui a pouco
DIAS_A_FRENTE = 14
STATUS = ("AGENDADO", "CANCELADO", "COMPARECEU", "FALTOU")
DIAS_CURTOS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]


class HorarioIndisponivel(Exception):
    pass


def ocupados(sessao: Session, de: datetime, ate: datetime) -> set[datetime]:
    return set(sessao.scalars(select(Agendamento.inicio).where(
        Agendamento.status == "AGENDADO", Agendamento.inicio >= de, Agendamento.inicio < ate)).all())


def horarios_livres(sessao: Session, perfil: PerfilNegocio, agora: datetime, fuso: str,
                    quantidade: int = 6) -> list[datetime]:
    """Próximos horários vagos dentro do expediente, a partir de agora + antecedência."""
    tz = ZoneInfo(fuso)
    local = agora.astimezone(tz)
    limite = agora + ANTECEDENCIA
    tomados = ocupados(sessao, agora, agora + timedelta(days=DIAS_A_FRENTE + 1))
    livres: list[datetime] = []
    for dias in range(DIAS_A_FRENTE + 1):
        dia = (local + timedelta(days=dias)).date()
        faixa = perfil.expediente.get(dia.weekday())
        if not faixa:
            continue
        inicio = datetime.combine(dia, faixa[0], tzinfo=tz)
        fim = datetime.combine(dia, faixa[1], tzinfo=tz)
        while inicio + DURACAO <= fim:
            if inicio >= limite and inicio not in tomados:
                livres.append(inicio)
                if len(livres) == quantidade:
                    return livres
            inicio += DURACAO
    return livres


def marcar(sessao: Session, perfil: PerfilNegocio, lead: Lead, conversa: Conversa | None, inicio: datetime,
           servico: str, por: str, relogio: Callable[[], datetime], fuso: str) -> Agendamento:
    agora = relogio()
    if inicio < agora:
        raise HorarioIndisponivel("Esse horário já passou.")
    local = inicio.astimezone(ZoneInfo(fuso))
    faixa = perfil.expediente.get(local.weekday())
    fim = local + DURACAO
    abertura = datetime.combine(local.date(), faixa[0], tzinfo=local.tzinfo) if faixa else None
    if (not faixa or local.time() < faixa[0] or fim.date() != local.date() or fim.time() > faixa[1]
            or (local - abertura) % DURACAO):
        raise HorarioIndisponivel("Fora dos horários da agenda.")
    if inicio in ocupados(sessao, inicio, inicio + timedelta(seconds=1)):
        raise HorarioIndisponivel("Esse horário acabou de ser ocupado.")
    agendamento = Agendamento(lead_id=lead.id, conversa_id=conversa.id if conversa else None, inicio=inicio,
                              servico=servico[:60], status="AGENDADO", criado_por=por, criado_em=agora)
    try:
        with sessao.begin_nested():  # savepoint: se outro paciente pegou o horário, só esta gravação volta
            sessao.add(agendamento)
            sessao.flush()
    except IntegrityError as erro:
        raise HorarioIndisponivel("Esse horário acabou de ser ocupado.") from erro
    return agendamento


def descrever(inicio: datetime, fuso: str) -> str:
    """'quinta, 10/12, às 9h'"""
    local = inicio.astimezone(ZoneInfo(fuso))
    return f"{DIAS[local.weekday()]}, {local:%d/%m}, às {hora_curta(local.time())}"


def rotulo_curto(inicio: datetime, fuso: str) -> str:
    """'Qui 10/12 às 9h' (cabe no título de 24 letras da lista do WhatsApp)"""
    local = inicio.astimezone(ZoneInfo(fuso))
    return f"{DIAS_CURTOS[local.weekday()]} {local:%d/%m} às {hora_curta(local.time())}"
