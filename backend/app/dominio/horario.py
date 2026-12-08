"""Horário de atendimento humano da loja (a IA responde 24h)."""

from datetime import datetime, time, timedelta

# weekday(): 0 = segunda ... 6 = domingo
EXPEDIENTE: dict[int, tuple[time, time]] = {
    0: (time(9), time(18)),
    1: (time(9), time(18)),
    2: (time(9), time(18)),
    3: (time(9), time(18)),
    4: (time(9), time(18)),
    5: (time(9), time(13)),
}
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
DESCRICAO = "segunda a sexta, das 9h às 18h, e sábado, das 9h às 13h"


def esta_aberto(agora: datetime) -> bool:
    faixa = EXPEDIENTE.get(agora.weekday())
    return faixa is not None and faixa[0] <= agora.time() < faixa[1]


def proxima_abertura(agora: datetime) -> datetime:
    """Primeiro horário de abertura depois de `agora` (considera hoje se ainda não abriu)."""
    for dias in range(0, 8):
        dia = agora + timedelta(days=dias)
        faixa = EXPEDIENTE.get(dia.weekday())
        if not faixa:
            continue
        abertura = dia.replace(hour=faixa[0].hour, minute=faixa[0].minute, second=0, microsecond=0)
        if abertura > agora:
            return abertura
    raise RuntimeError("Expediente sem nenhum dia de abertura.")


def descrever_abertura(agora: datetime) -> str:
    abertura = proxima_abertura(agora)
    if abertura.date() == agora.date():
        return f"hoje às {abertura.hour}h"
    if abertura.date() == (agora + timedelta(days=1)).date():
        return f"amanhã às {abertura.hour}h"
    return f"{DIAS[abertura.weekday()]} às {abertura.hour}h"
