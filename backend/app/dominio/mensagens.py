from enum import StrEnum


class AutorMensagem(StrEnum):
    CLIENTE = "CLIENTE"
    BOT = "BOT"
    ATENDENTE = "ATENDENTE"
    SISTEMA = "SISTEMA"  # avisos internos, que só aparecem no painel
