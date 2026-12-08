from datetime import datetime

from app.dominio.horario import descrever_abertura, esta_aberto, proxima_abertura


def test_aberto_em_dia_de_semana_no_horario():
    assert esta_aberto(datetime(2026, 12, 7, 9, 0))  # segunda 9h
    assert not esta_aberto(datetime(2026, 12, 7, 18, 0))  # segunda 18h já fechou
    assert esta_aberto(datetime(2026, 12, 12, 12, 59))  # sábado
    assert not esta_aberto(datetime(2026, 12, 12, 13, 0))
    assert not esta_aberto(datetime(2026, 12, 13, 10, 0))  # domingo


def test_proxima_abertura():
    assert proxima_abertura(datetime(2026, 12, 7, 7, 30)) == datetime(2026, 12, 7, 9, 0)  # hoje
    assert proxima_abertura(datetime(2026, 12, 7, 19, 0)) == datetime(2026, 12, 8, 9, 0)  # amanhã
    assert proxima_abertura(datetime(2026, 12, 12, 14, 0)) == datetime(2026, 12, 14, 9, 0)  # sáb -> seg


def test_descricao_da_abertura():
    assert descrever_abertura(datetime(2026, 12, 7, 7, 30)) == "hoje às 9h"
    assert descrever_abertura(datetime(2026, 12, 7, 19, 0)) == "amanhã às 9h"
    assert descrever_abertura(datetime(2026, 12, 12, 14, 0)) == "segunda às 9h"
