"""Máquina de estados da conversa.

    BOT ──(cliente pede / IA não sabe)──▶ FILA ──(atendente assume / distribuição)──▶ HUMANO
     ▲  ◀────────(cliente sai da fila)────┘                                            │
     └────────────────────────(atendente devolve para a IA)────────────────────────────┘
    Qualquer estado ativo ──(encerrar)──▶ ENCERRADA ──(cliente volta a escrever)──▶ BOT

Transferências: para outra fila a conversa volta a esperar (→ FILA); para uma
pessoa ela já fica com quem recebeu (→ HUMANO).

Toda mudança passa por `validar_transicao`, então não existe atalho que deixe
a conversa num estado inválido (por exemplo, devolver para a IA uma conversa
que ninguém assumiu).
"""

from enum import StrEnum


class EstadoConversa(StrEnum):
    BOT = "BOT"
    FILA = "FILA"
    HUMANO = "HUMANO"
    ENCERRADA = "ENCERRADA"


class MotivoTransicao(StrEnum):
    CLIENTE_PEDIU_HUMANO = "CLIENTE_PEDIU_HUMANO"
    IA_SEM_RESPOSTA = "IA_SEM_RESPOSTA"
    CLIENTE_SAIU_DA_FILA = "CLIENTE_SAIU_DA_FILA"
    ATENDENTE_ASSUMIU = "ATENDENTE_ASSUMIU"
    ATENDENTE_DEVOLVEU = "ATENDENTE_DEVOLVEU"
    ENCERRADA_PELO_ATENDENTE = "ENCERRADA_PELO_ATENDENTE"
    CLIENTE_VOLTOU = "CLIENTE_VOLTOU"
    DISTRIBUIDA = "DISTRIBUIDA"  # a distribuição automática escolheu um atendente livre
    TRANSFERIDA_FILA = "TRANSFERIDA_FILA"
    TRANSFERIDA_ATENDENTE = "TRANSFERIDA_ATENDENTE"
    ENCAMINHADA_PELA_IA = "ENCAMINHADA_PELA_IA"  # orientação da IA manda direto para uma fila


E = EstadoConversa
M = MotivoTransicao

TRANSICOES: dict[tuple[EstadoConversa, EstadoConversa], set[MotivoTransicao]] = {
    (E.BOT, E.FILA): {M.CLIENTE_PEDIU_HUMANO, M.IA_SEM_RESPOSTA, M.ENCAMINHADA_PELA_IA, M.TRANSFERIDA_FILA},
    (E.FILA, E.BOT): {M.CLIENTE_SAIU_DA_FILA},
    (E.FILA, E.FILA): {M.TRANSFERIDA_FILA},
    (E.HUMANO, E.FILA): {M.TRANSFERIDA_FILA},
    (E.BOT, E.HUMANO): {M.ATENDENTE_ASSUMIU, M.TRANSFERIDA_ATENDENTE},
    (E.FILA, E.HUMANO): {M.ATENDENTE_ASSUMIU, M.DISTRIBUIDA, M.TRANSFERIDA_ATENDENTE},
    (E.HUMANO, E.HUMANO): {M.TRANSFERIDA_ATENDENTE},
    (E.HUMANO, E.BOT): {M.ATENDENTE_DEVOLVEU},
    (E.BOT, E.ENCERRADA): {M.ENCERRADA_PELO_ATENDENTE},
    (E.FILA, E.ENCERRADA): {M.ENCERRADA_PELO_ATENDENTE},
    (E.HUMANO, E.ENCERRADA): {M.ENCERRADA_PELO_ATENDENTE},
    (E.ENCERRADA, E.BOT): {M.CLIENTE_VOLTOU},
}


class TransicaoInvalida(Exception):
    def __init__(self, de: EstadoConversa, para: EstadoConversa, motivo: MotivoTransicao):
        self.de, self.para, self.motivo = de, para, motivo
        super().__init__(f"Não é possível passar de {de} para {para} ({motivo}).")


def validar_transicao(de: EstadoConversa, para: EstadoConversa, motivo: MotivoTransicao) -> None:
    if motivo not in TRANSICOES.get((de, para), set()):
        raise TransicaoInvalida(de, para, motivo)
