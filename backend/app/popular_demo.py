"""Gera uma semana de conversas para o painel não começar vazio.

Usa o roteiro do modelo de negócio atual e roda os mesmos fluxos do atendimento
de verdade (IA simulada, filas, distribuição, transferências, etiquetas), só que
com o relógio voltado no tempo. Uso: `python -m app.popular_demo`.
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
from app.models import (
    Agendamento,
    Atendente,
    Conversa,
    Etiqueta,
    Faq,
    Fila,
    Lead,
    MemoriaResposta,
    Mensagem,
    Orientacao,
    PerguntaPendente,
    RodadaProva,
)
from app.servicos import agenda, memoria, negocio
from app.servicos.atendimento import Atendimento
from app.servicos.operacao import MOTIVOS_ENCERRAMENTO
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
        sessao.execute(delete(Agendamento))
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
    """Uma semana de atendimentos já encerrados e o movimento de agora (fila, conversas em andamento)."""
    aleatorio = random.Random(semente)
    perfil = negocio.carregar(sessao)
    modelo = MODELOS.get(perfil.modelo, MODELOS[MODELO_PADRAO])
    interesses = [f"int_{codigo}" for codigo in perfil.rotulos]
    sem_resposta = list(modelo.sem_resposta_demo)
    proposta, aceite, confirmacao = modelo.conversa_atendente
    ia = ProvedorSimulado()
    equipe = sessao.scalars(select(Atendente).where(Atendente.ativo.is_(True)).order_by(Atendente.id)).all()
    gestor = next((a for a in equipe if a.papel == "GESTOR"), equipe[0])
    filas = sessao.scalars(select(Fila).where(Fila.ativa.is_(True)).order_by(Fila.ordem)).all()
    etiquetas = sessao.scalars(select(Etiqueta).order_by(Etiqueta.id)).all()
    for pessoa in equipe:
        pessoa.status = "OFFLINE"
    sessao.commit()
    criados = 0

    def da_fila(fila_id: int | None) -> Atendente:
        candidatos = [a for a in equipe if a.papel != "GESTOR" and fila_id in {f.id for f in a.filas}]
        return aleatorio.choice(candidatos) if candidatos else gestor

    def etiquetar(atendimento: Atendimento, conversa: Conversa, quantas: int) -> None:
        if etiquetas and quantas:
            escolhidas = aleatorio.sample(etiquetas, min(quantas, len(etiquetas)))
            atendimento.definir_etiquetas(conversa.id, [e.id for e in escolhidas])

    # Algumas respostas aprovadas pela equipe no começo da semana (viram memória)
    semana_passada = agora - timedelta(days=7)
    for pergunta_faq in modelo.memorias_demo:
        faq = sessao.scalar(select(Faq).where(Faq.pergunta == pergunta_faq))
        if faq:
            memoria.aprovar(sessao, lambda: semana_passada, pergunta=faq.pergunta, resposta=faq.resposta,
                            origem="aprovada", fontes=[f"Pergunta frequente: {faq.pergunta}"], faq_id=faq.id,
                            aprovada_por=gestor.nome)
    sessao.commit()

    def nova_conversa(i: int, nome: str, inicio: datetime):
        relogio = Relogio(inicio)
        atendimento = Atendimento(sessao, ia, cfg, relogio, CentralTempoReal())
        telefone = f"552199{i:07d}"

        def diz(texto=None, opcao=None):
            atendimento.receber_do_cliente(telefone, texto, opcao, nome)
            relogio.passar(aleatorio.uniform(0.3, 2))

        return relogio, atendimento, telefone, diz

    # ---------------------------------------------------------- semana passada: atendimentos encerrados
    for i, nome in enumerate(NOMES):
        dias_atras = aleatorio.choice([1, 1, 2, 2, 3, 3, 4, 5, 5, 6])
        inicio = (agora - timedelta(days=dias_atras)).replace(hour=12 + aleatorio.randint(0, 7),
                                                              minute=aleatorio.randint(0, 59))
        relogio, atendimento, telefone, diz = nova_conversa(i, nome, inicio)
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
            else:  # pergunta que a base não cobre, repetida: a IA passa para a equipe
                duvida = aleatorio.randrange(len(sem_resposta))
                diz(sem_resposta[duvida])
                diz(sem_resposta[duvida])
            conversa = sessao.scalar(select(Conversa).where(Conversa.telefone == telefone))
            relogio.passar(aleatorio.uniform(1, 12))
            atendente = da_fila(conversa.fila_id)
            atendimento.assumir(conversa.id, atendente)
            relogio.passar(1)
            avaliar = aleatorio.random()
            if avaliar < 0.6:  # quem assume confere a última resposta da IA (👍 vira memória, 👎 vira pendência)
                ultima_ia = sessao.scalars(
                    select(Mensagem).where(Mensagem.conversa_id == conversa.id,
                                           Mensagem.origem_resposta.in_(["groq", "simulado"]))
                    .order_by(Mensagem.id.desc())
                ).first()
                if ultima_ia is not None:
                    atendimento.avaliar_resposta(ultima_ia.id, "ERRADA" if avaliar < 0.07 else "CERTA", atendente.nome)
            if len(filas) > 1 and aleatorio.random() < 0.3:  # passou para outro setor
                destino = aleatorio.choice([f for f in filas if f.id != conversa.fila_id])
                atendimento.transferir(conversa.id, atendente, fila_id=destino.id,
                                       nota=f"Paciente precisa de {destino.nome.lower()}, já expliquei o básico.")
                relogio.passar(aleatorio.uniform(2, 15))
                atendente = da_fila(destino.id)
                atendimento.assumir(conversa.id, atendente)
                relogio.passar(1)
            if roteiro >= 0.75 and duvida < len(modelo.respostas_equipe_demo):
                atendimento.responder_como_atendente(conversa.id, atendente, modelo.respostas_equipe_demo[duvida])
                relogio.passar(2)
            atendimento.responder_como_atendente(conversa.id, atendente, proposta)
            relogio.passar(3)
            diz(aceite)
            atendimento.responder_como_atendente(conversa.id, atendente, confirmacao)
            etiquetar(atendimento, conversa, aleatorio.randint(1, 2))
            relogio.passar(2)
            atendimento.encerrar(conversa.id, atendente, aleatorio.choice(MOTIVOS_ENCERRAMENTO[:3]))
            lead = conversa.lead
            lead.status = aleatorio.choice([StatusLead.CONVERTIDO, StatusLead.CONVERTIDO, StatusLead.PERDIDO,
                                            StatusLead.EM_ATENDIMENTO])
            if lead.status == StatusLead.CONVERTIDO:
                lead.observacao = modelo.observacao_convertido
            sessao.commit()
        criados += 1

    if perfil.agendamento_online:
        marcar_exemplos(sessao, cfg, perfil, agora, aleatorio, [a.nome for a in equipe])

    # ---------------------------------------------------------- agora: equipe trabalhando
    # Quem está online recebe pela distribuição automática; quem está na pausa não recebe.
    base = len(NOMES)
    atendentes = [a for a in equipe if a.papel != "GESTOR"]
    principal = atendentes[0]  # fica com a fila padrão cheia
    principal.limite_conversas = 3
    sessao.commit()
    inicio_agora = agora - timedelta(minutes=50)
    relogio_equipe = Relogio(inicio_agora)
    equipe_atend = Atendimento(sessao, ia, cfg, relogio_equipe, CentralTempoReal())
    for pessoa in atendentes:
        equipe_atend.mudar_status(pessoa, "ONLINE")
    if len(atendentes) > 1:
        equipe_atend.mudar_status(atendentes[1], "PAUSA")

    ao_vivo = ["Carolina Mendes", "Rodrigo Farias", "Helena Prado", "Igor Santana", "Juliana Prates", "Kátia Ribeiro",
               "Leonardo Assis", "Mirela Fontes"]
    padrao = next((f for f in filas if f.padrao), filas[0])
    outra = next((f for f in filas if f.id != padrao.id), None)
    for j, nome in enumerate(ao_vivo):
        inicio = inicio_agora + timedelta(minutes=j * 6)
        relogio, atendimento, telefone, diz = nova_conversa(base + j, nome, inicio)
        diz("oi")
        if j < 6:
            diz(opcao=f"int_{next(iter(padrao.interesses), next(iter(perfil.rotulos)))}")
        else:
            diz(opcao=aleatorio.choice(interesses))
        diz(aleatorio.choice(modelo.perguntas_demo))
        if j == 5:  # orientação da equipe: palavra de urgência vai direto para a fila certa
            regra = sessao.scalar(select(Orientacao).where(Orientacao.ativa.is_(True), Orientacao.fila_id.is_not(None))
                                  .order_by(Orientacao.id))
            if regra and regra.gatilhos:
                diz(f"{regra.gatilhos[0].capitalize()}, o que eu faço?")
                criados += 1
                continue
        if j >= 6:  # ainda conversando com a IA
            if j == 7 and perfil.agendamento_online:  # a IA marca a avaliação sozinha
                diz("Quero marcar uma avaliação")
                ultima = sessao.scalars(select(Mensagem).join(Conversa).where(Conversa.telefone == telefone)
                                        .order_by(Mensagem.id.desc())).first()
                horarios = [o["id"] for o in (ultima.opcoes or []) if o["id"].startswith("agenda_")]
                if horarios:
                    diz(opcao=horarios[min(2, len(horarios) - 1)])
            continue
        diz("Quero falar com um atendente")
        conversa = sessao.scalar(select(Conversa).where(Conversa.telefone == telefone))
        if conversa.estado == "HUMANO":
            dono = conversa.atendente
            relogio.passar(1)
            atendimento.responder_como_atendente(conversa.id, dono, proposta)
            relogio.passar(2)
            diz(aceite)
            if etiquetas:  # etiquetas de quem está começando: primeira consulta, orçamento, convênio
                atendimento.definir_etiquetas(conversa.id, [etiquetas[j % min(3, len(etiquetas))].id])
            if j == 1 and outra is not None:  # mandou para outro setor com uma nota
                atendimento.transferir(conversa.id, dono, fila_id=outra.id,
                                       nota="Quer saber valores e parcelamento. Já passei o horário da avaliação.")
            elif j == 2:
                atendimento.nota_interna(conversa.id, dono, "Paciente tem convênio, conferir a carteirinha.")
        criados += 1
    sessao.commit()
    return criados


def marcar_exemplos(sessao: Session, cfg: Configuracoes, perfil, agora: datetime, aleatorio: random.Random,
                    equipe: list[str]) -> None:
    """Agenda das duas semanas: consultas que já aconteceram (com presença e falta) e as próximas."""
    leads = sessao.scalars(select(Lead).where(Lead.telefone.like("552199%")).order_by(Lead.id)).all()
    if not leads:
        return
    quem = ["Assistente virtual", "Assistente virtual", *equipe]
    passados = agenda.horarios_livres(sessao, perfil, agora - timedelta(days=12), cfg.fuso_horario, 200)
    passados = [h for h in passados if h < agora - timedelta(hours=1)]
    for inicio in sorted(aleatorio.sample(passados, min(16, len(passados)))):
        lead = aleatorio.choice(leads)
        status = aleatorio.choices(["COMPARECEU", "FALTOU", "CANCELADO"], [8, 2, 1])[0]
        sessao.add(Agendamento(lead_id=lead.id, inicio=inicio, servico=_servico(perfil, lead), status=status,
                               criado_por=aleatorio.choice(quem), criado_em=inicio - timedelta(days=2)))
    futuros = agenda.horarios_livres(sessao, perfil, agora, cfg.fuso_horario, 120)
    pacientes = aleatorio.sample(leads, len(leads))
    for n, inicio in enumerate(sorted(aleatorio.sample(futuros, min(14, len(futuros))))):
        lead = pacientes[n % len(pacientes)]
        criado_em = agora - timedelta(hours=aleatorio.randint(2, 60))
        sessao.add(Agendamento(lead_id=lead.id, inicio=inicio, servico=_servico(perfil, lead), status="AGENDADO",
                               criado_por=aleatorio.choice(quem), criado_em=criado_em))
    sessao.commit()


def _servico(perfil, lead: Lead) -> str:
    return perfil.rotulos.get(lead.interesse or "", "Avaliação")[:60]


def aplicar(codigo: str) -> None:
    """Troca o negócio inteiro pelo modelo pronto (usado no workflow da versão online)."""
    with SessaoLocal() as sessao:
        negocio.aplicar_modelo(sessao, codigo)
        sessao.commit()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 2 and sys.argv[1] == "--modelo" and sys.argv[2]:
        aplicar(sys.argv[2])
        print(f"Modelo {sys.argv[2]} aplicado.")
    print(f"{popular()} conversas de exemplo criadas.")
