from datetime import datetime, time

from app.dominio.horario import descrever_abertura, descrever_expediente, esta_aberto, proxima_abertura

SEMANA = {d: (time(9), time(18)) for d in range(5)}
LOJA = {**SEMANA, 5: (time(9), time(13))}


def test_aberto_em_dia_de_semana_no_horario():
    assert esta_aberto(datetime(2026, 12, 7, 9, 0), LOJA)  # segunda 9h
    assert not esta_aberto(datetime(2026, 12, 7, 18, 0), LOJA)  # segunda 18h já fechou
    assert esta_aberto(datetime(2026, 12, 12, 12, 59), LOJA)  # sábado
    assert not esta_aberto(datetime(2026, 12, 12, 13, 0), LOJA)
    assert not esta_aberto(datetime(2026, 12, 13, 10, 0), LOJA)  # domingo


def test_proxima_abertura():
    assert proxima_abertura(datetime(2026, 12, 7, 7, 30), LOJA) == datetime(2026, 12, 7, 9, 0)  # hoje
    assert proxima_abertura(datetime(2026, 12, 7, 19, 0), LOJA) == datetime(2026, 12, 8, 9, 0)  # amanhã
    assert proxima_abertura(datetime(2026, 12, 12, 14, 0), LOJA) == datetime(2026, 12, 14, 9, 0)  # sáb -> seg


def test_descricao_da_abertura():
    assert descrever_abertura(datetime(2026, 12, 7, 7, 30), LOJA) == "hoje às 9h"
    assert descrever_abertura(datetime(2026, 12, 7, 19, 0), LOJA) == "amanhã às 9h"
    assert descrever_abertura(datetime(2026, 12, 12, 14, 0), LOJA) == "segunda às 9h"
    meia = {0: (time(8, 30), time(12))}
    assert descrever_abertura(datetime(2026, 12, 7, 7, 0), meia) == "hoje às 8h30"


def test_descricao_do_expediente_agrupa_dias_iguais():
    assert descrever_expediente(LOJA) == "segunda a sexta, das 9h às 18h, e sábado, das 9h às 13h"
    assert descrever_expediente(SEMANA) == "segunda a sexta, das 9h às 18h"
    assert descrever_expediente({1: (time(8), time(12)), 3: (time(8), time(12))}) == (
        "terça, das 8h às 12h, e quinta, das 8h às 12h"
    )
    assert descrever_expediente({5: (time(9), time(14)), 6: (time(9), time(14))}) == "sábado e domingo, das 9h às 14h"
    assert descrever_expediente({}) == "sem atendimento humano no momento"
