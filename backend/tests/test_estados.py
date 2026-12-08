import pytest

from app.dominio.estados import EstadoConversa as E
from app.dominio.estados import MotivoTransicao as M
from app.dominio.estados import TransicaoInvalida, validar_transicao


@pytest.mark.parametrize("de,para,motivo", [
    (E.BOT, E.FILA, M.CLIENTE_PEDIU_HUMANO),
    (E.BOT, E.FILA, M.IA_SEM_RESPOSTA),
    (E.FILA, E.HUMANO, M.ATENDENTE_ASSUMIU),
    (E.BOT, E.HUMANO, M.ATENDENTE_ASSUMIU),
    (E.HUMANO, E.BOT, M.ATENDENTE_DEVOLVEU),
    (E.FILA, E.BOT, M.CLIENTE_SAIU_DA_FILA),
    (E.HUMANO, E.ENCERRADA, M.ENCERRADA_PELO_ATENDENTE),
    (E.ENCERRADA, E.BOT, M.CLIENTE_VOLTOU),
])
def test_transicoes_validas(de, para, motivo):
    validar_transicao(de, para, motivo)


@pytest.mark.parametrize("de,para,motivo", [
    (E.FILA, E.BOT, M.ATENDENTE_DEVOLVEU),  # ninguém assumiu, não dá para devolver
    (E.ENCERRADA, E.HUMANO, M.ATENDENTE_ASSUMIU),
    (E.HUMANO, E.FILA, M.CLIENTE_PEDIU_HUMANO),  # já está com humano
    (E.ENCERRADA, E.ENCERRADA, M.ENCERRADA_PELO_ATENDENTE),
    (E.BOT, E.FILA, M.ATENDENTE_ASSUMIU),  # motivo não combina com a transição
])
def test_transicoes_invalidas(de, para, motivo):
    with pytest.raises(TransicaoInvalida):
        validar_transicao(de, para, motivo)
