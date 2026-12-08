"""Horário de atendimento humano (a IA responde 24h).

O expediente vem das configurações do negócio: {weekday: (abre, fecha)},
com weekday() do Python (0 = segunda ... 6 = domingo).
"""

from datetime import datetime, time, timedelta

Expediente = dict[int, tuple[time, time]]

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def esta_aberto(agora: datetime, expediente: Expediente) -> bool:
    faixa = expediente.get(agora.weekday())
    return faixa is not None and faixa[0] <= agora.time() < faixa[1]


def proxima_abertura(agora: datetime, expediente: Expediente) -> datetime:
    """Primeiro horário de abertura depois de `agora` (considera hoje se ainda não abriu)."""
    for dias in range(0, 8):
        dia = agora + timedelta(days=dias)
        faixa = expediente.get(dia.weekday())
        if not faixa:
            continue
        abertura = dia.replace(hour=faixa[0].hour, minute=faixa[0].minute, second=0, microsecond=0)
        if abertura > agora:
            return abertura
    raise RuntimeError("Expediente sem nenhum dia de abertura.")


def hora(t: time) -> str:
    return f"{t.hour}h" if t.minute == 0 else f"{t.hour}h{t.minute:02d}"


def descrever_abertura(agora: datetime, expediente: Expediente) -> str:
    abertura = proxima_abertura(agora, expediente)
    if abertura.date() == agora.date():
        return f"hoje às {hora(abertura.time())}"
    if abertura.date() == (agora + timedelta(days=1)).date():
        return f"amanhã às {hora(abertura.time())}"
    return f"{DIAS[abertura.weekday()]} às {hora(abertura.time())}"


def descrever_expediente(expediente: Expediente) -> str:
    """Agrupa dias seguidos com o mesmo horário: "segunda a sexta, das 9h às 18h, e sábado, das 9h às 13h"."""
    grupos: list[tuple[int, int, tuple[time, time]]] = []
    for dia in range(7):
        faixa = expediente.get(dia)
        if faixa is None:
            continue
        if grupos and grupos[-1][1] == dia - 1 and grupos[-1][2] == faixa:
            grupos[-1] = (grupos[-1][0], dia, faixa)
        else:
            grupos.append((dia, dia, faixa))
    if not grupos:
        return "sem atendimento humano no momento"
    partes = []
    for inicio, fim, (abre, fecha) in grupos:
        if inicio == fim:
            dias = DIAS[inicio]
        elif fim == inicio + 1:
            dias = f"{DIAS[inicio]} e {DIAS[fim]}"
        else:
            dias = f"{DIAS[inicio]} a {DIAS[fim]}"
        partes.append(f"{dias}, das {hora(abre)} às {hora(fecha)}")
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + ", e " + partes[-1]
