"""Memória de respostas aprovadas.

Quando uma pessoa marca uma resposta da IA como certa (ou escreve a resposta certa),
ela vira memória. Se outro cliente perguntar algo parecido, o bot responde direto da
memória: não chama a IA, não gasta token e responde na hora.

"Parecido" é medido com trigramas do PostgreSQL (extensão pg_trgm) sobre as palavras
importantes da pergunta: "Qual é o prazo de entrega?" e "qual o prazo da entrega"
viram a mesma chave "prazo entrega".

Cada memória guarda de onde veio a resposta (pergunta frequente e documentos). Se a
fonte for editada ou apagada, a memória fica inativa, para o bot não repetir uma
informação velha (ex.: preço que mudou).
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models import MemoriaResposta
from app.servicos.conhecimento import termos_relevantes

SIMILARIDADE_MINIMA = 0.6

BUSCA = text("""
    SELECT id, similarity(chave, :chave) AS similaridade
    FROM memoria_resposta
    WHERE ativa AND similarity(chave, :chave) >= :minimo
    ORDER BY similaridade DESC, usos DESC, id DESC
    LIMIT 1
""")


@dataclass(frozen=True)
class MemoriaEncontrada:
    memoria: MemoriaResposta
    similaridade: float


def chave_da_pergunta(pergunta: str) -> str:
    return " ".join(sorted(termos_relevantes(pergunta)))


def buscar(sessao: Session, pergunta: str) -> MemoriaEncontrada | None:
    chave = chave_da_pergunta(pergunta)
    if not chave:
        return None
    linha = sessao.execute(BUSCA, {"chave": chave, "minimo": SIMILARIDADE_MINIMA}).first()
    if linha is None:
        return None
    return MemoriaEncontrada(sessao.get(MemoriaResposta, linha.id), round(float(linha.similaridade), 3))


def usar(memoria: MemoriaResposta, agora: datetime) -> None:
    memoria.usos += 1
    memoria.usada_em = agora


def aprovar(
    sessao: Session,
    relogio: Callable[[], datetime],
    *,
    pergunta: str,
    resposta: str,
    origem: str,
    fontes: list[str] | None = None,
    faq_id: int | None = None,
    documento_ids: list[int] | None = None,
    modelo: str | None = None,
    aprovada_por: str | None = None,
) -> MemoriaResposta:
    """Guarda a resposta. Se já existe memória ativa com a mesma chave, ela é substituída."""
    chave = chave_da_pergunta(pergunta)
    if not chave:
        raise ValueError("A pergunta não tem palavras suficientes para virar memória.")
    for antiga in sessao.scalars(
        select(MemoriaResposta).where(MemoriaResposta.chave == chave, MemoriaResposta.ativa.is_(True))
    ):
        antiga.ativa = False
        antiga.motivo_inativa = "Substituída por uma resposta mais nova"
    memoria = MemoriaResposta(
        pergunta=pergunta.strip(), chave=chave, resposta=resposta.strip(), fontes=fontes or [],
        faq_id=faq_id, documento_ids=documento_ids or [], origem=origem, modelo=modelo,
        aprovada_por=aprovada_por, usos=0, ativa=True, criado_em=relogio(),
    )
    sessao.add(memoria)
    sessao.flush()
    return memoria


def invalidar_por_fonte(sessao: Session, *, faq_id: int | None = None, documento_id: int | None = None,
                        motivo: str) -> int:
    """Desativa as memórias que usaram esta pergunta frequente ou este documento."""
    total = 0
    for memoria in sessao.scalars(select(MemoriaResposta).where(MemoriaResposta.ativa.is_(True))):
        if (faq_id is not None and memoria.faq_id == faq_id) or (
            documento_id is not None and documento_id in (memoria.documento_ids or [])
        ):
            memoria.ativa = False
            memoria.motivo_inativa = motivo
            total += 1
    return total
