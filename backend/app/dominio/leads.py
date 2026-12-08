from enum import StrEnum


class StatusLead(StrEnum):
    NOVO = "NOVO"
    EM_ATENDIMENTO = "EM_ATENDIMENTO"
    CONVERTIDO = "CONVERTIDO"
    PERDIDO = "PERDIDO"


# Ambientes que a loja fictícia vende. O código vira o id da opção (int_cozinha).
INTERESSES: dict[str, str] = {
    "cozinha": "Cozinha",
    "dormitorio": "Dormitório",
    "closet": "Closet",
    "banheiro": "Banheiro",
    "sala": "Sala e home theater",
    "home_office": "Home office",
    "area_servico": "Área de serviço",
}
