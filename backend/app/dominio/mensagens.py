from enum import StrEnum


class AutorMensagem(StrEnum):
    CLIENTE = "CLIENTE"
    BOT = "BOT"
    ATENDENTE = "ATENDENTE"
    SISTEMA = "SISTEMA"  # avisos internos, que só aparecem no painel
    NOTA = "NOTA"  # nota interna da equipe: o cliente nunca vê
