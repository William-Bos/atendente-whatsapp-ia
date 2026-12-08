from enum import StrEnum


class StatusLead(StrEnum):
    NOVO = "NOVO"
    EM_ATENDIMENTO = "EM_ATENDIMENTO"
    CONVERTIDO = "CONVERTIDO"
    PERDIDO = "PERDIDO"

