"""Orientações da equipe para a IA.

- A instrução de toda orientação publicada vai no prompt (a IA da Groq segue).
- Se a orientação tem palavras de gatilho e uma fila, a mensagem que bate com o
  gatilho vai direto para a fila, sem depender do modelo (regra determinística,
  como um gatilho do Zendesk). Isso vale também com a IA local.
"""

import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ia.texto import normalizar
from app.models import Fila, Orientacao


def publicadas(sessao: Session, incluir_rascunhos: bool = False) -> list[Orientacao]:
    consulta = select(Orientacao).order_by(Orientacao.id)
    if not incluir_rascunhos:
        consulta = consulta.where(Orientacao.ativa.is_(True))
    return list(sessao.scalars(consulta).all())


def instrucoes(lista: list[Orientacao]) -> list[str]:
    return [f"{o.titulo}: {o.instrucao}" for o in lista]


def gatilho_encontrado(orientacao: Orientacao, texto: str) -> str | None:
    texto_norm = normalizar(texto)
    for gatilho in orientacao.gatilhos or []:
        if re.search(rf"\b{re.escape(normalizar(gatilho))}\b", texto_norm):
            return gatilho
    return None


def encaminhamento(lista: list[Orientacao], texto: str) -> tuple[Orientacao, Fila] | None:
    """Primeira orientação com fila cujo gatilho aparece na mensagem."""
    for orientacao in lista:
        if orientacao.fila is not None and orientacao.fila.ativa and gatilho_encontrado(orientacao, texto):
            return orientacao, orientacao.fila
    return None


def limpar_gatilhos(gatilhos: list[str]) -> list[str]:
    vistos: dict[str, None] = {}
    for g in gatilhos:
        g = " ".join(g.strip().lower().split())
        if g:
            vistos[g] = None
    return list(vistos)[:40]
