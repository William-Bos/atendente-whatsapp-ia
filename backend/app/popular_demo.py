"""Gera uma semana de conversas fictícias para o painel não começar vazio.

Roda os mesmos fluxos do atendimento de verdade (IA simulada, fila, atendentes),
só que com o relógio voltado no tempo. Uso: `python -m app.popular_demo`.
Telefones começam com 552199, para não misturar com os clientes do simulador.
"""

import random
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select

from app.config import obter_configuracoes
from app.db import SessaoLocal
from app.dominio.leads import StatusLead
from app.ia.simulado import ProvedorSimulado
from app.models import Conversa, Faq, Lead, MemoriaResposta, Mensagem, PerguntaPendente, RodadaProva
from app.servicos import memoria
from app.servicos.atendimento import Atendimento
from app.tempo_real import CentralTempoReal

NOMES = [
    "Ana Beatriz", "Bruno Rocha", "Camila Duarte", "Diego Martins", "Eduarda Lopes", "Felipe Araújo",
    "Gabriela Nunes", "Henrique Teixeira", "Isabela Freitas", "Lucas Barbosa", "Larissa Pinto", "Marcos Vieira",
    "Natália Ramos", "Otávio Cardoso", "Patrícia Gomes", "Renato Dias", "Sabrina Melo", "Thiago Moreira",
    "Vanessa Castro", "William Rezende", "Yasmin Correia", "Paulo Henrique",
]
PERGUNTAS = [
    "Qual o prazo de entrega?", "Vocês parcelam no cartão?", "O orçamento é grátis?", "Qual a garantia?",
    "Onde fica a loja?", "Quanto custa o metro linear?", "Qual material vocês usam?", "Atendem minha cidade?",
]
SEM_RESPOSTA = ["Vocês vendem colchão?", "Tem sofá retrátil?", "Fazem cortina ou persiana?"]
INTERESSES = ["int_cozinha", "int_cozinha", "int_dormitorio", "int_closet", "int_home_office", "int_sala",
              "int_banheiro"]


class Relogio:
    def __init__(self, agora: datetime):
        self.agora = agora

    def __call__(self) -> datetime:
        return self.agora

    def passar(self, minutos: float) -> None:
        self.agora += timedelta(minutes=minutos)


def popular(semente: int = 7) -> int:
    aleatorio = random.Random(semente)
    cfg = obter_configuracoes()
    ia = ProvedorSimulado()
    agora = datetime.now(UTC)
    criados = 0

    with SessaoLocal() as sessao:
        antigas = sessao.scalars(select(Conversa.id).where(Conversa.telefone.like("552199%"))).all()
        sessao.execute(delete(Mensagem).where(Mensagem.conversa_id.in_(antigas)))
        sessao.execute(delete(Conversa).where(Conversa.id.in_(antigas)))
        sessao.execute(delete(Lead).where(Lead.telefone.like("552199%")))
        sessao.execute(delete(MemoriaResposta))
        sessao.execute(delete(PerguntaPendente))
        sessao.execute(delete(RodadaProva))
        sessao.commit()

        # Algumas respostas aprovadas por atendentes no começo da semana (viram memória)
        semana_passada = agora - timedelta(days=7)
        for pergunta_faq, aprovador in [("Qual o prazo de entrega?", "Ana"), ("Qual a garantia?", "Bruno"),
                                        ("Quais as formas de pagamento?", "Ana")]:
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
            diz(opcao=aleatorio.choice(INTERESSES))
            for pergunta in aleatorio.sample(PERGUNTAS, aleatorio.randint(1, 3)):
                diz(pergunta)

            roteiro = aleatorio.random()
            if roteiro < 0.4:  # IA resolveu
                diz("obrigado!")
            else:
                if roteiro < 0.75:
                    diz("Quero falar com um consultor")
                else:
                    diz(SEM_RESPOSTA[0])
                    diz(aleatorio.choice(SEM_RESPOSTA[1:]))
                conversa = sessao.scalar(select(Conversa).where(Conversa.telefone == telefone))
                relogio.passar(aleatorio.uniform(1, 12))
                atendente = aleatorio.choice(cfg.atendentes)
                atendimento.assumir(conversa.id, atendente)
                relogio.passar(1)
                atendimento.responder_como_atendente(conversa.id, atendente, "Posso agendar a medição esta semana?")
                relogio.passar(3)
                diz("Pode ser quinta de manhã")
                atendimento.responder_como_atendente(conversa.id, atendente, "Combinado! Quinta às 10h. 😊")
                relogio.passar(2)
                atendimento.encerrar(conversa.id, atendente)
                lead = conversa.lead
                lead.status = aleatorio.choice([StatusLead.CONVERTIDO, StatusLead.CONVERTIDO, StatusLead.PERDIDO,
                                                StatusLead.EM_ATENDIMENTO])
                if lead.status == StatusLead.CONVERTIDO:
                    lead.observacao = "Medição feita, projeto aprovado."
                sessao.commit()
            criados += 1
    return criados


if __name__ == "__main__":
    print(f"{popular()} conversas de demonstração criadas.")
