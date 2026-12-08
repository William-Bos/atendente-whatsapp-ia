"""Gera uma semana de conversas fictícias para o painel não começar vazio.

Usa o roteiro do modelo de negócio atual (móveis, clínica ou imobiliária) e
roda os mesmos fluxos do atendimento de verdade (IA simulada, fila, atendentes),
só que com o relógio voltado no tempo. Uso: `python -m app.popular_demo`.
Telefones começam com 552199, para não misturar com os clientes do simulador.
"""

import random
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import Configuracoes, obter_configuracoes
from app.db import SessaoLocal
from app.dominio.leads import StatusLead
from app.dominio.modelos_negocio import MODELO_PADRAO, MODELOS
from app.ia.simulado import ProvedorSimulado
from app.models import Conversa, Faq, Lead, MemoriaResposta, Mensagem, PerguntaPendente, RodadaProva
from app.servicos import memoria, negocio
from app.servicos.atendimento import Atendimento
from app.tempo_real import CentralTempoReal

NOMES = [
    "Ana Beatriz", "Bruno Rocha", "Camila Duarte", "Diego Martins", "Eduarda Lopes", "Felipe Araújo",
    "Gabriela Nunes", "Henrique Teixeira", "Isabela Freitas", "Lucas Barbosa", "Larissa Pinto", "Marcos Vieira",
    "Natália Ramos", "Otávio Cardoso", "Patrícia Gomes", "Renato Dias", "Sabrina Melo", "Thiago Moreira",
    "Vanessa Castro", "William Rezende", "Yasmin Correia", "Paulo Henrique",
]


class Relogio:
    def __init__(self, agora: datetime):
        self.agora = agora

    def __call__(self) -> datetime:
        return self.agora

    def passar(self, minutos: float) -> None:
        self.agora += timedelta(minutes=minutos)


def popular(semente: int = 7) -> int:
    """Apaga os exemplos antigos e gera novos para o negócio configurado agora."""
    with SessaoLocal() as sessao:
        antigas = sessao.scalars(select(Conversa.id).where(Conversa.telefone.like("552199%"))).all()
        sessao.execute(delete(Mensagem).where(Mensagem.conversa_id.in_(antigas)))
        sessao.execute(delete(Conversa).where(Conversa.id.in_(antigas)))
        sessao.execute(delete(Lead).where(Lead.telefone.like("552199%")))
        sessao.execute(delete(MemoriaResposta))
        sessao.execute(delete(PerguntaPendente))
        sessao.execute(delete(RodadaProva))
        sessao.commit()
        return gerar_conversas(sessao, obter_configuracoes(), datetime.now(UTC), semente)


def gerar_conversas(sessao: Session, cfg: Configuracoes, agora: datetime, semente: int = 7) -> int:
    """Uma semana de conversas usando o roteiro do modelo de negócio atual."""
    aleatorio = random.Random(semente)
    perfil = negocio.carregar(sessao)
    modelo = MODELOS.get(perfil.modelo, MODELOS[MODELO_PADRAO])
    interesses = [f"int_{codigo}" for codigo in perfil.rotulos]
    sem_resposta = list(modelo.sem_resposta_demo)
    proposta, aceite, confirmacao = modelo.conversa_atendente
    ia = ProvedorSimulado()
    criados = 0

    # Algumas respostas aprovadas por atendentes no começo da semana (viram memória)
    semana_passada = agora - timedelta(days=7)
    for pergunta_faq, aprovador in zip(modelo.memorias_demo, perfil.atendentes * 3, strict=False):
        faq = sessao.scalar(select(Faq).where(Faq.pergunta == pergunta_faq))
        if faq:
            memoria.aprovar(sessao, lambda: semana_passada, pergunta=faq.pergunta, resposta=faq.resposta,
                            origem="aprovada", fontes=[f"Pergunta frequente: {faq.pergunta}"], faq_id=faq.id,
                            aprovada_por=aprovador)
    sessao.commit()

    for i, nome in enumerate(NOMES):
        dias_atras = aleatorio.choice([0, 1, 1, 2, 2, 3, 3, 4, 5, 5, 6])
        inicio = (agora - timedelta(days=dias_atras)).replace(hour=12 + aleatorio.randint(0, 7),
                                                              minute=aleatorio.randint(0, 59))
        if inicio > agora:
            inicio -= timedelta(days=1)
        relogio = Relogio(inicio)
        atendimento = Atendimento(sessao, ia, cfg, relogio, CentralTempoReal())
        telefone = f"552199{i:07d}"

        def diz(texto=None, opcao=None, _t=telefone, _a=atendimento, _r=relogio, _n=nome):
            _a.receber_do_cliente(_t, texto, opcao, _n)
            _r.passar(aleatorio.uniform(0.3, 2))

        diz("oi")
        diz(opcao=aleatorio.choice(interesses))
        for pergunta in aleatorio.sample(modelo.perguntas_demo, aleatorio.randint(1, 3)):
            diz(pergunta)

        roteiro = aleatorio.random()
        if roteiro < 0.4:  # IA resolveu
            diz("obrigado!")
        else:
            if roteiro < 0.75:
                diz("Quero falar com um atendente")
            else:
                diz(sem_resposta[0])
                diz(aleatorio.choice(sem_resposta[1:]))
            conversa = sessao.scalar(select(Conversa).where(Conversa.telefone == telefone))
            relogio.passar(aleatorio.uniform(1, 12))
            atendente = aleatorio.choice(perfil.atendentes)
            atendimento.assumir(conversa.id, atendente)
            relogio.passar(1)
            atendimento.responder_como_atendente(conversa.id, atendente, proposta)
            relogio.passar(3)
            diz(aceite)
            atendimento.responder_como_atendente(conversa.id, atendente, confirmacao)
            relogio.passar(2)
            atendimento.encerrar(conversa.id, atendente)
            lead = conversa.lead
            lead.status = aleatorio.choice([StatusLead.CONVERTIDO, StatusLead.CONVERTIDO, StatusLead.PERDIDO,
                                            StatusLead.EM_ATENDIMENTO])
            if lead.status == StatusLead.CONVERTIDO:
                lead.observacao = modelo.observacao_convertido
            sessao.commit()
        criados += 1
    return criados


if __name__ == "__main__":
    print(f"{popular()} conversas de demonstração criadas.")
