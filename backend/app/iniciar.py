"""Primeira vez: deixa o sistema pronto para usar (clínica, equipe, filas, base de conhecimento e exemplos).

Roda depois das migrações. Se o banco já tem conversas, não mexe em nada.
Uso: python -m app.iniciar
"""

from sqlalchemy import select

from app.db import SessaoLocal
from app.models import Conversa
from app.popular_demo import aplicar, popular

MODELO_INICIAL = "clinica"


def iniciar() -> bool:
    with SessaoLocal() as sessao:
        if sessao.scalar(select(Conversa.id).limit(1)) is not None:
            return False
    aplicar(MODELO_INICIAL)
    popular()
    return True


if __name__ == "__main__":
    if iniciar():
        print("Pronto: Sorriso Pleno Odontologia com equipe, filas e conversas de exemplo.")
        print("Entre com helena@sorrisopleno.com.br (gestora) ou fernanda@sorrisopleno.com.br, senha painel123.")
    else:
        print("Banco já tem dados: nada a fazer.")
