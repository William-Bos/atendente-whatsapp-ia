"""Regras do atendimento: IA responde, fila de espera e passagem para humano.

Fluxo de uma mensagem do cliente (`receber_do_cliente`):

1. Acha ou cria a conversa e o lead (o telefone é a chave dos dois).
2. Grava a mensagem do cliente.
3. Decide quem responde pelo estado da conversa:
   - BOT: a IA responde. Se o cliente pede atendente, ou a IA não sabe responder
     duas vezes seguidas, a conversa vai para a FILA.
   - FILA: ninguém responde o conteúdo; o bot só lembra a posição na fila
     (no máximo uma vez a cada 5 minutos, para não virar spam).
   - HUMANO: o bot fica quieto; a mensagem aparece no painel do atendente.
   - ENCERRADA: a conversa reabre com a IA.

Toda mudança de estado passa por `_mudar_estado`, que valida a transição e
grava um `EventoConversa`. Os eventos de tempo real só saem depois do commit.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import Configuracoes
from app.dominio import horario
from app.dominio.estados import EstadoConversa as E
from app.dominio.estados import MotivoTransicao as M
from app.dominio.estados import validar_transicao
from app.dominio.leads import StatusLead
from app.dominio.mensagens import AutorMensagem
from app.dominio.negocio import PerfilNegocio, dados_para_ia
from app.ia.base import ContextoIA, FaqContexto, Intencao, ProvedorIA, TrechoContexto, TrocaMensagem
from app.ia.simulado import identificar_interesse
from app.ia.texto import normalizar
from app.models import (
    Atendente,
    Conversa,
    Etiqueta,
    EventoConversa,
    Faq,
    Fila,
    Lead,
    MemoriaResposta,
    Mensagem,
    PerguntaPendente,
    atendente_fila,
)
from app.schemas import ConversaResumo, MensagemOut
from app.servicos import agenda, copiloto, memoria, negocio, operacao, orientacoes
from app.servicos.conhecimento import buscar_trechos
from app.tempo_real import CentralTempoReal
from app.whatsapp.mensageiro import MensageiroSimulado, MensageiroWhatsApp

INTERVALO_AVISO_FILA = timedelta(minutes=5)

OPCAO_HUMANO = {"id": "humano", "titulo": "Falar com atendente"}
OPCAO_MENU = {"id": "menu", "titulo": "Ver opções"}
OPCAO_SAIR_FILA = {"id": "sair_fila", "titulo": "Voltar para a assistente"}
OPCAO_AGENDAR = {"id": "agendar", "titulo": "Ver horários livres"}


class ConversaNaoEncontrada(Exception):
    pass


class OperacaoNaoPermitida(Exception):
    """Ação válida em tese, mas não no estado atual (ex.: outro atendente já assumiu)."""


class Atendimento:
    def __init__(
        self,
        sessao: Session,
        ia: ProvedorIA,
        cfg: Configuracoes,
        relogio: Callable[[], datetime],
        central: CentralTempoReal,
        mensageiro: MensageiroWhatsApp | None = None,
    ):
        self.sessao = sessao
        self.ia = ia
        self.cfg = cfg
        self.relogio = relogio
        self.central = central
        self.mensageiro = mensageiro or MensageiroSimulado(sessao, relogio)
        self._mensagens_novas: list[Mensagem] = []
        self._conversas_alteradas: dict[int, Conversa] = {}
        self._perfil: PerfilNegocio | None = None
        self._equipe_alterada = False
        self._agenda_alterada = False

    @property
    def perfil(self) -> PerfilNegocio:
        """Configurações do negócio, lidas uma vez por requisição."""
        if self._perfil is None:
            self._perfil = negocio.carregar(self.sessao)
        return self._perfil

    # ------------------------------------------------------------------ cliente

    def receber_do_cliente(
        self, telefone: str, texto: str | None = None, opcao_id: str | None = None, nome_perfil: str | None = None
    ) -> list[Mensagem]:
        conversa = self._obter_ou_criar(telefone, nome_perfil)
        conversa.nao_lidas += 1
        texto_cliente = texto.strip() if texto else self._titulo_da_opcao(conversa, opcao_id)
        self._registrar(self.mensageiro.enviar_texto(conversa, texto_cliente, autor=AutorMensagem.CLIENTE,
                                                     nome_autor=conversa.lead.nome))
        inicio = len(self._mensagens_novas)

        if conversa.estado == E.ENCERRADA:
            self._mudar_estado(conversa, E.BOT, M.CLIENTE_VOLTOU)
            conversa.tentativas_sem_resposta = 0

        if conversa.estado == E.BOT:
            self._atender_com_ia(conversa, texto, opcao_id)
        elif conversa.estado == E.FILA:
            self._cliente_na_fila(conversa, opcao_id)
        # HUMANO: o atendente responde pelo painel

        respostas = [m for m in self._mensagens_novas[inicio:] if m.autor == AutorMensagem.BOT]
        self._confirmar()
        return respostas

    def _atender_com_ia(self, conversa: Conversa, texto: str | None, opcao_id: str | None) -> None:
        lead = conversa.lead
        if opcao_id:
            if opcao_id == OPCAO_HUMANO["id"]:
                self._enviar_para_fila(conversa, M.CLIENTE_PEDIU_HUMANO)
            elif opcao_id == OPCAO_AGENDAR["id"] and self.perfil.agendamento_online:
                self._oferecer_horarios(conversa)
            elif opcao_id.startswith("agenda_") and self.perfil.agendamento_online:
                self._marcar_pelo_whatsapp(conversa, opcao_id)
            elif opcao_id.startswith("int_") and opcao_id[4:] in self.perfil.rotulos:
                lead.interesse = opcao_id[4:]
                rotulo = self.perfil.rotulos[lead.interesse]
                botoes = [OPCAO_AGENDAR, OPCAO_HUMANO] if self.perfil.agendamento_online else [OPCAO_HUMANO]
                self._bot_botoes(conversa, self.perfil.resposta_interesse.format(interesse=rotulo), botoes)
            else:  # "menu" ou opção antiga que não vale mais
                self._enviar_menu(conversa, saudacao=False)
            return

        # Orientação com gatilho e fila (ex.: "dor forte" -> Urgência) vale antes de qualquer resposta
        regras = orientacoes.publicadas(self.sessao)
        achou = orientacoes.encaminhamento(regras, texto or "")
        if achou is not None:
            orientacao, fila = achou
            orientacao.usos += 1
            identificado = identificar_interesse(normalizar(texto or ""), self.perfil.sinonimos)
            if identificado and not lead.interesse:
                lead.interesse = identificado
            self._enviar_para_fila(conversa, M.ENCAMINHADA_PELA_IA, fila, detalhe=orientacao.titulo)
            return

        lembrada = memoria.buscar(self.sessao, texto or "")
        if lembrada is not None:
            # Pergunta parecida já teve resposta aprovada: responde sem chamar a IA
            memoria.usar(lembrada.memoria, self.relogio())
            conversa.tentativas_sem_resposta = 0
            self._registrar(self.mensageiro.enviar_texto(
                conversa, lembrada.memoria.resposta, origem="memoria", fontes=lembrada.memoria.fontes or None,
                referencias={"faqId": lembrada.memoria.faq_id, "documentoIds": lembrada.memoria.documento_ids},
                memoria_id=lembrada.memoria.id,
            ))
            return

        resposta = self.ia.responder(self._contexto(conversa, texto or "", regras))
        if resposta.nome and not _mesmo_nome(lead.nome, resposta.nome):
            lead.nome = resposta.nome
        if resposta.interesse:
            lead.interesse = resposta.interesse

        match resposta.intencao:
            case Intencao.HUMANO:
                self._enviar_para_fila(conversa, M.CLIENTE_PEDIU_HUMANO)
            case Intencao.AGENDAR:
                conversa.tentativas_sem_resposta = 0
                self._oferecer_horarios(conversa)
            case Intencao.SAUDACAO:
                conversa.tentativas_sem_resposta = 0
                self._enviar_menu(conversa, saudacao=True)
            case Intencao.NAO_SEI:
                self._registrar_pendencia(texto or "", conversa.telefone)
                conversa.tentativas_sem_resposta += 1
                if conversa.tentativas_sem_resposta >= self.cfg.limite_tentativas_sem_resposta:
                    self._enviar_para_fila(conversa, M.IA_SEM_RESPOSTA)
                else:
                    self._bot_botoes(
                        conversa,
                        "Hmm, essa eu não sei responder com certeza 🤔 Pode perguntar de outro jeito? "
                        "Se preferir, te passo para alguém do nosso time.",
                        [OPCAO_HUMANO, OPCAO_MENU],
                    )
            case Intencao.RESPONDER | Intencao.DESPEDIDA:
                conversa.tentativas_sem_resposta = 0
                self._registrar(self.mensageiro.enviar_texto(
                    conversa, resposta.texto, origem=resposta.origem, fontes=list(resposta.fontes) or None,
                    referencias={"faqId": resposta.faq_id, "documentoIds": list(resposta.documento_ids)},
                    modelo=resposta.modelo,
                ))

    def _cliente_na_fila(self, conversa: Conversa, opcao_id: str | None) -> None:
        if opcao_id == OPCAO_SAIR_FILA["id"]:
            self._mudar_estado(conversa, E.BOT, M.CLIENTE_SAIU_DA_FILA)
            conversa.entrou_fila_em = None
            conversa.motivo_fila = None
            conversa.tentativas_sem_resposta = 0
            self._bot_texto(conversa, "Tudo bem! Voltei a te atender por aqui. O que você quer saber? 🙂")
            return

        ultima_do_bot = self.sessao.scalar(
            select(func.max(Mensagem.criado_em)).where(
                Mensagem.conversa_id == conversa.id, Mensagem.autor == AutorMensagem.BOT
            )
        )
        if ultima_do_bot is None or self.relogio() - ultima_do_bot >= INTERVALO_AVISO_FILA:
            posicao = self.posicao_na_fila(conversa)
            self._bot_botoes(
                conversa,
                f"Recebi sua mensagem e ela já está com o nosso time. Você é o *{posicao}º* da fila. 🙏",
                [OPCAO_SAIR_FILA],
            )

    # ---------------------------------------------------------------- atendente

    def assumir(self, conversa_id: int, quem: Atendente) -> Conversa:
        """Pega uma conversa da fila (ou da IA) para si."""
        conversa = self._buscar(conversa_id, travar=True)
        if conversa.estado == E.HUMANO:
            dono = conversa.atendente.nome if conversa.atendente else "outra pessoa"
            raise OperacaoNaoPermitida(f"{dono} já está atendendo esta conversa.")
        if conversa.estado == E.FILA and not self._pode_mexer_na_fila(quem, conversa.fila_id):
            raise OperacaoNaoPermitida("Esta conversa está numa fila que não é sua.")
        self._atribuir(conversa, quem, M.ATENDENTE_ASSUMIU, por=quem)
        self._distribuir()
        self._confirmar()
        return conversa

    def assumir_proxima(self, quem: Atendente) -> Conversa:
        """Pega a conversa que está há mais tempo esperando nas filas da pessoa.

        `FOR UPDATE SKIP LOCKED` faz dois atendentes clicando juntos pegarem conversas diferentes.
        """
        consulta = (
            select(Conversa)
            .where(Conversa.estado == E.FILA)
            .order_by(Conversa.entrou_fila_em, Conversa.id)
            .limit(1)
            .with_for_update(skip_locked=True, of=Conversa)
        )
        if quem.papel != "GESTOR":
            consulta = consulta.where(Conversa.fila_id.in_([f.id for f in quem.filas]))
        conversa = self.sessao.scalar(consulta)
        if conversa is None:
            raise ConversaNaoEncontrada("Ninguém esperando nas suas filas.")
        return self.assumir(conversa.id, quem)

    def transferir(self, conversa_id: int, quem: Atendente, fila_id: int | None = None,
                   atendente_id: int | None = None, nota: str | None = None) -> Conversa:
        """Passa a conversa para outra fila (volta a esperar) ou direto para uma pessoa."""
        conversa = self._buscar(conversa_id, travar=True)
        if conversa.estado == E.ENCERRADA:
            raise OperacaoNaoPermitida("A conversa está encerrada.")
        if not self._pode_transferir(quem, conversa):
            dono = conversa.atendente.nome if conversa.atendente else "outra pessoa"
            raise OperacaoNaoPermitida(f"Esta conversa está com {dono}.")
        nota = (nota or "").strip() or None
        if nota:
            self._gravar_nota(conversa, quem, nota)

        if fila_id is not None:
            fila = self.sessao.get(Fila, fila_id)
            if fila is None or not fila.ativa:
                raise ConversaNaoEncontrada("Fila não encontrada.")
            if conversa.estado == E.FILA and conversa.fila_id == fila.id:
                raise OperacaoNaoPermitida(f"A conversa já está na fila {fila.nome}.")
            self._mudar_estado(conversa, E.FILA, M.TRANSFERIDA_FILA, quem.nome, fila=fila.nome, detalhe=nota)
            conversa.fila_id, conversa.fila = fila.id, fila
            conversa.atendente_id, conversa.atendente, conversa.atribuida_em = None, None, None
            self._equipe_alterada = True
            conversa.entrou_fila_em = self.relogio()
            conversa.motivo_fila = M.TRANSFERIDA_FILA
            self.sessao.flush()
            if not self._distribuir(prioridade=conversa):
                self._bot_texto(conversa, f"Vou te passar para o time de *{fila.nome}*. "
                                          "Já já alguém continua seu atendimento por aqui. 🙏")
        else:
            destino = self.sessao.get(Atendente, atendente_id)
            if destino is None or not destino.ativo:
                raise ConversaNaoEncontrada("Pessoa não encontrada.")
            if conversa.atendente_id == destino.id:
                raise OperacaoNaoPermitida(f"A conversa já está com {destino.nome}.")
            self._atribuir(conversa, destino, M.TRANSFERIDA_ATENDENTE, por=quem, detalhe=nota)
            self._distribuir()
        self._confirmar()
        return conversa

    def responder_como_atendente(self, conversa_id: int, quem: Atendente, texto: str) -> Mensagem:
        conversa = self._buscar(conversa_id)
        self._exigir_dono(conversa, quem)
        mensagem = self.mensageiro.enviar_texto(conversa, texto.strip(), autor=AutorMensagem.ATENDENTE,
                                                nome_autor=quem.nome)
        self._registrar(mensagem)
        conversa.nao_lidas = 0
        self._confirmar()
        return mensagem

    def nota_interna(self, conversa_id: int, quem: Atendente, texto: str) -> Mensagem:
        """Recado para a equipe dentro da conversa. Não vai para o WhatsApp."""
        conversa = self._buscar(conversa_id)
        mensagem = self._gravar_nota(conversa, quem, texto.strip())
        self._confirmar()
        return mensagem

    def devolver_para_ia(self, conversa_id: int, quem: Atendente) -> Conversa:
        conversa = self._buscar(conversa_id, travar=True)
        self._exigir_dono(conversa, quem, gestor_pode=True)
        self._mudar_estado(conversa, E.BOT, M.ATENDENTE_DEVOLVEU, quem.nome)
        self._limpar_atendimento(conversa)
        self._bot_texto(
            conversa,
            "Voltei! Sou a assistente virtual e sigo por aqui. "
            "Se precisar falar com alguém do time de novo, é só pedir. 😉",
        )
        self._distribuir()
        self._confirmar()
        return conversa

    def encerrar(self, conversa_id: int, quem: Atendente, motivo: str = "Dúvida resolvida",
                 observacao: str | None = None) -> Conversa:
        conversa = self._buscar(conversa_id, travar=True)
        if conversa.estado == E.HUMANO:
            self._exigir_dono(conversa, quem, gestor_pode=True)
        detalhe = motivo.strip() + (f" — {observacao.strip()}" if observacao and observacao.strip() else "")
        self._mudar_estado(conversa, E.ENCERRADA, M.ENCERRADA_PELO_ATENDENTE, quem.nome, detalhe=detalhe)
        self._limpar_atendimento(conversa)
        self._bot_texto(conversa, "Atendimento encerrado. Obrigado pelo contato! Se precisar, é só mandar um oi. 👋")
        self._distribuir()
        self._confirmar()
        return conversa

    def definir_etiquetas(self, conversa_id: int, ids: list[int]) -> Conversa:
        conversa = self._buscar(conversa_id)
        etiquetas = self.sessao.scalars(select(Etiqueta).where(Etiqueta.id.in_(ids))).all() if ids else []
        if len(etiquetas) != len(set(ids)):
            raise ConversaNaoEncontrada("Etiqueta não encontrada.")
        conversa.etiquetas = sorted(etiquetas, key=lambda e: e.nome)
        self._conversas_alteradas[conversa.id] = conversa
        self._confirmar()
        return conversa

    def mudar_status(self, atendente: Atendente, status: str) -> Atendente:
        """Online recebe conversas; pausa e offline não recebem (as que já tem continuam com a pessoa)."""
        atendente.status = status
        self.sessao.flush()
        if status == "ONLINE":
            self._distribuir()
        self._equipe_alterada = True
        self._confirmar()
        return atendente

    def distribuir(self) -> int:
        """Roda a distribuição (ex.: depois de mudar o limite de alguém). Devolve quantas conversas saíram da fila."""
        total = len(self._distribuir())
        self._confirmar()
        return total

    def avaliar_resposta(self, mensagem_id: int, avaliacao: str, quem: str | None = None,
                         correcao: str | None = None) -> Mensagem:
        """Certo/errado numa resposta da IA.

        CERTA: vira memória. ERRADA com correção: a correção vira memória. ERRADA sem
        correção: vira pendência na base de conhecimento para alguém ensinar.
        """
        mensagem = self.sessao.get(Mensagem, mensagem_id)
        if mensagem is None:
            raise ConversaNaoEncontrada(f"Mensagem {mensagem_id} não encontrada.")
        if mensagem.autor != AutorMensagem.BOT or mensagem.origem_resposta not in ("groq", "simulado", "memoria"):
            raise OperacaoNaoPermitida("Só dá para avaliar respostas escritas pela IA.")
        pergunta = self.sessao.scalar(
            select(Mensagem.texto).where(
                Mensagem.conversa_id == mensagem.conversa_id, Mensagem.autor == AutorMensagem.CLIENTE,
                Mensagem.id < mensagem.id,
            ).order_by(Mensagem.id.desc()).limit(1)
        ) or ""
        referencias = mensagem.referencias or {}
        mensagem.avaliacao = avaliacao

        if avaliacao == "CERTA" or (correcao and correcao.strip()):
            certa = avaliacao == "CERTA"
            memoria.aprovar(
                self.sessao, self.relogio, pergunta=pergunta,
                resposta=mensagem.texto if certa else correcao,
                origem="aprovada" if certa else "corrigida",
                fontes=(mensagem.fontes or []) if certa else [],
                faq_id=referencias.get("faqId") if certa else None,
                documento_ids=(referencias.get("documentoIds") or []) if certa else [],
                modelo=mensagem.modelo, aprovada_por=quem,
            )
        else:
            conversa = self.sessao.get(Conversa, mensagem.conversa_id)
            self.sessao.add(PerguntaPendente(texto=pergunta, telefone=conversa.telefone, motivo="RESPOSTA_ERRADA",
                                             resposta_errada=mensagem.texto, criado_em=self.relogio()))
            if mensagem.memoria_id:  # a memória deu resposta errada: tira de circulação
                lembrada = self.sessao.get(MemoriaResposta, mensagem.memoria_id)
                if lembrada and lembrada.ativa:
                    lembrada.ativa = False
                    lembrada.motivo_inativa = "Marcada como errada no atendimento"
        self.sessao.commit()
        return mensagem

    def marcar_como_lida(self, conversa_id: int) -> Conversa:
        conversa = self._buscar(conversa_id)
        conversa.nao_lidas = 0
        self._conversas_alteradas[conversa.id] = conversa
        self._confirmar()
        return conversa

    # ------------------------------------------------------------------ consultas

    def posicao_na_fila(self, conversa: Conversa) -> int | None:
        if conversa.estado != E.FILA or conversa.entrou_fila_em is None:
            return None
        na_frente = self.sessao.scalar(
            select(func.count()).select_from(Conversa).where(
                Conversa.estado == E.FILA,
                Conversa.fila_id.is_not_distinct_from(conversa.fila_id),
                (Conversa.entrou_fila_em < conversa.entrou_fila_em)
                | ((Conversa.entrou_fila_em == conversa.entrou_fila_em) & (Conversa.id < conversa.id)),
            )
        )
        return (na_frente or 0) + 1

    def resumo(self, conversa: Conversa) -> ConversaResumo:
        ultima = self.sessao.scalar(
            select(Mensagem.texto).where(Mensagem.conversa_id == conversa.id).order_by(Mensagem.id.desc()).limit(1)
        )
        resumo = ConversaResumo.model_validate(conversa)
        resumo.posicao_fila = self.posicao_na_fila(conversa)
        resumo.ultima_mensagem = ultima
        return resumo

    # ------------------------------------------------------------------ internos

    def _obter_ou_criar(self, telefone: str, nome_perfil: str | None) -> Conversa:
        conversa = self.sessao.scalar(
            select(Conversa).where(Conversa.telefone == telefone).with_for_update(of=Conversa)
        )
        if conversa:
            if nome_perfil and not conversa.lead.nome:
                conversa.lead.nome = nome_perfil.strip()
            return conversa
        lead = self.sessao.scalar(select(Lead).where(Lead.telefone == telefone))
        if lead is None:
            lead = Lead(telefone=telefone, nome=(nome_perfil or "").strip() or None, status=StatusLead.NOVO,
                        criado_em=self.relogio(), atualizado_em=self.relogio())
            self.sessao.add(lead)
            self.sessao.flush()
        conversa = Conversa(telefone=telefone, lead=lead, lead_id=lead.id, estado=E.BOT,
                            tentativas_sem_resposta=0, nao_lidas=0, criado_em=self.relogio())
        self.sessao.add(conversa)
        self.sessao.flush()
        return conversa

    def _buscar(self, conversa_id: int, travar: bool = False) -> Conversa:
        consulta = select(Conversa).where(Conversa.id == conversa_id)
        if travar:
            consulta = consulta.with_for_update(of=Conversa)
        conversa = self.sessao.scalar(consulta)
        if conversa is None:
            raise ConversaNaoEncontrada(f"Conversa {conversa_id} não encontrada.")
        return conversa

    def _exigir_dono(self, conversa: Conversa, quem: Atendente, gestor_pode: bool = False) -> None:
        if conversa.estado != E.HUMANO:
            raise OperacaoNaoPermitida("Assuma a conversa antes de responder.")
        if conversa.atendente_id != quem.id and not (gestor_pode and quem.papel == "GESTOR"):
            dono = conversa.atendente.nome if conversa.atendente else "outra pessoa"
            raise OperacaoNaoPermitida(f"Esta conversa está com {dono}.")

    @staticmethod
    def _pode_mexer_na_fila(quem: Atendente, fila_id: int | None) -> bool:
        return quem.papel == "GESTOR" or fila_id is None or fila_id in {f.id for f in quem.filas}

    def _pode_transferir(self, quem: Atendente, conversa: Conversa) -> bool:
        if quem.papel == "GESTOR" or conversa.estado == E.BOT:
            return True
        if conversa.estado == E.HUMANO:
            return conversa.atendente_id == quem.id
        return self._pode_mexer_na_fila(quem, conversa.fila_id)

    def _mudar_estado(self, conversa: Conversa, para: E, motivo: M, atendente: str | None = None, *,
                      para_atendente: str | None = None, fila: str | None = None, detalhe: str | None = None) -> None:
        de = E(conversa.estado)
        validar_transicao(de, para, motivo)
        conversa.estado = para
        self.sessao.add(EventoConversa(
            conversa_id=conversa.id, de=de, para=para, motivo=motivo, atendente=atendente,
            para_atendente=para_atendente, fila=fila or (conversa.fila.nome if conversa.fila else None),
            detalhe=detalhe, criado_em=self.relogio(),
        ))
        self._conversas_alteradas[conversa.id] = conversa

    def _atribuir(self, conversa: Conversa, atendente: Atendente, motivo: M, por: Atendente | None = None,
                  detalhe: str | None = None) -> None:
        """Conversa passa a ser de `atendente`, que se apresenta ao cliente."""
        if conversa.fila_id is None:
            fila = operacao.fila_para_interesse(self.sessao, conversa.lead.interesse)
            conversa.fila_id, conversa.fila = (fila.id, fila) if fila else (None, None)
        self._mudar_estado(conversa, E.HUMANO, motivo, por.nome if por else None, para_atendente=atendente.nome,
                           detalhe=detalhe)
        conversa.atendente_id, conversa.atendente = atendente.id, atendente
        conversa.atribuida_em = self.relogio()
        conversa.entrou_fila_em = None
        conversa.tentativas_sem_resposta = 0
        atendente.ultima_atribuicao_em = self.relogio()
        self._equipe_alterada = True
        if conversa.lead.status == StatusLead.NOVO:
            conversa.lead.status = StatusLead.EM_ATENDIMENTO
        nome = f", {conversa.lead.nome.split()[0]}" if conversa.lead.nome else ""
        primeiro = atendente.nome.split()[0] if not atendente.nome.startswith(("Dr.", "Dra.")) else \
            " ".join(atendente.nome.split()[:2])
        self._registrar(self.mensageiro.enviar_texto(
            conversa, f"Oi{nome}! Aqui é {primeiro}, {self.perfil.cargo_atendente} da {self.perfil.nome}. "
            "Já li a conversa, vou continuar seu atendimento. 😊",
            autor=AutorMensagem.ATENDENTE, nome_autor=atendente.nome, origem="apresentacao",
        ))
        self.sessao.flush()

    def _distribuir(self, prioridade: Conversa | None = None) -> list[int]:
        """Distribuição automática: cada conversa da fila vai para quem está online, faz parte da fila e
        tem vaga (menos conversas que o limite). Entre os livres, ganha quem tem menos conversas e,
        no empate, quem recebeu há mais tempo. A fila anda por ordem de chegada.

        Um lock do Postgres (pg_advisory_xact_lock) evita que duas requisições ao mesmo tempo
        passem do limite de alguém. Devolve os ids das conversas distribuídas; se `prioridade`
        foi passada, devolve vazio quando ela continuou esperando.
        """
        self.sessao.execute(text("SELECT pg_advisory_xact_lock(7316)"))
        esperando = self.sessao.scalars(
            select(Conversa).where(Conversa.estado == E.FILA).order_by(Conversa.entrou_fila_em, Conversa.id)
        ).all()
        if not esperando:
            return []
        carga = (
            select(func.count()).select_from(Conversa)
            .where(Conversa.atendente_id == Atendente.id, Conversa.estado == E.HUMANO)
            .correlate(Atendente).scalar_subquery()
        )
        distribuidas: list[int] = []
        for conversa in esperando:
            livre = self.sessao.scalar(
                select(Atendente)
                .join(atendente_fila, atendente_fila.c.atendente_id == Atendente.id)
                .where(atendente_fila.c.fila_id == conversa.fila_id, Atendente.ativo.is_(True),
                       Atendente.status == "ONLINE", carga < Atendente.limite_conversas)
                .order_by(carga, Atendente.ultima_atribuicao_em.asc().nulls_first(), Atendente.id)
                .limit(1)
            )
            if livre is None:
                continue
            self._atribuir(conversa, livre, M.DISTRIBUIDA)
            distribuidas.append(conversa.id)
        if prioridade is not None and prioridade.id not in distribuidas:
            return []
        return distribuidas

    def _gravar_nota(self, conversa: Conversa, quem: Atendente, texto: str) -> Mensagem:
        mensagem = Mensagem(conversa_id=conversa.id, autor=AutorMensagem.NOTA, nome_autor=quem.nome, tipo="texto",
                            texto=texto, criado_em=self.relogio())
        self.sessao.add(mensagem)
        self.sessao.flush()
        self._registrar(mensagem)
        return mensagem

    def _enviar_para_fila(self, conversa: Conversa, motivo: M, fila: Fila | None = None,
                          detalhe: str | None = None) -> None:
        fila = fila or operacao.fila_para_interesse(self.sessao, conversa.lead.interesse)
        conversa.fila_id, conversa.fila = (fila.id, fila) if fila else (None, None)
        self._mudar_estado(conversa, E.FILA, motivo, detalhe=detalhe)
        conversa.entrou_fila_em = self.relogio()
        conversa.motivo_fila = motivo
        self.sessao.flush()
        if self._distribuir(prioridade=conversa):
            return  # já tinha alguém livre: o atendente se apresenta
        posicao = self.posicao_na_fila(conversa)

        if motivo == M.IA_SEM_RESPOSTA:
            inicio = "Não quero te passar informação errada, então vou chamar alguém do nosso time."
        elif motivo == M.ENCAMINHADA_PELA_IA and fila is not None:
            inicio = f"Entendi. Vou te passar agora para o time de *{fila.nome}*."
        else:
            inicio = "Claro! Vou te passar para alguém do nosso time."

        agora_local = self.relogio().astimezone(ZoneInfo(self.cfg.fuso_horario))
        if horario.esta_aberto(agora_local, self.perfil.expediente):
            fim = f"Você é o *{posicao}º* da fila e logo alguém te responde por aqui."
        else:
            fim = (
                f"Nosso time atende {self.perfil.descricao_horario}. Sua mensagem ficou registrada e a gente te "
                f"responde {horario.descrever_abertura(agora_local, self.perfil.expediente)}."
            )
        self._bot_botoes(conversa, f"{inicio} {fim}", [OPCAO_SAIR_FILA])

    def _enviar_menu(self, conversa: Conversa, saudacao: bool) -> None:
        nome = conversa.lead.nome
        if saudacao:
            ola = f"Olá, {nome.split()[0]}! " if nome else "Olá! "
            texto = (
                f"{ola}Sou a assistente virtual da *{self.perfil.nome}* {self.perfil.emoji}\n"
                f"{self.perfil.apresentacao} {self.perfil.pergunta_menu}"
            )
        else:
            texto = self.perfil.pergunta_menu
        opcoes = [{"id": f"int_{codigo}", "titulo": rotulo} for codigo, rotulo in self.perfil.rotulos.items()]
        opcoes.append({**OPCAO_HUMANO, "descricao": "Atendimento com uma pessoa do nosso time"})
        self._registrar(self.mensageiro.enviar_lista(conversa, texto, opcoes))

    def _contexto(self, conversa: Conversa, texto: str, regras: list | None = None) -> ContextoIA:
        faqs = self.sessao.scalars(select(Faq).where(Faq.ativo.is_(True)).order_by(Faq.id)).all()
        anteriores = self.sessao.scalars(
            select(Mensagem)
            .where(Mensagem.conversa_id == conversa.id, Mensagem.autor.in_([AutorMensagem.CLIENTE, AutorMensagem.BOT]))
            .order_by(Mensagem.id.desc())
            .limit(9)
        ).all()
        historico = [
            TrocaMensagem("cliente" if m.autor == AutorMensagem.CLIENTE else "loja", m.texto)
            for m in reversed(anteriores[1:])  # a primeira é a mensagem atual
        ]
        return ContextoIA(
            mensagem=texto,
            faqs=[FaqContexto(f.id, f.pergunta, f.resposta, f.palavras_chave) for f in faqs],
            historico=historico,
            nome_cliente=conversa.lead.nome,
            trechos=[
                TrechoContexto(t.id, t.documento, t.texto, t.cobertura, t.termos_encontrados, t.documento_id)
                for t in buscar_trechos(self.sessao, texto)
            ],
            orientacoes=orientacoes.instrucoes(regras if regras is not None else orientacoes.publicadas(self.sessao)),
            **dados_para_ia(self.perfil),
        )

    # ------------------------------------------------------------------ copiloto

    def sugerir_resposta(self, conversa_id: int) -> dict:
        """Rascunho de resposta para a última pergunta do paciente, com as fontes. Não envia nada."""
        conversa = self._buscar(conversa_id)
        lista = copiloto.mensagens(self.sessao, conversa.id)
        pergunta = copiloto.ultima_pergunta(lista)
        vazio = {"texto": None, "fontes": [], "origem": None, "pergunta": pergunta}
        if pergunta is None:
            return {**vazio, "aviso": "O paciente ainda não escreveu nada."}
        lembrada = memoria.buscar(self.sessao, pergunta)
        if lembrada is not None:
            return {**vazio, "texto": lembrada.memoria.resposta, "fontes": lembrada.memoria.fontes or [],
                    "origem": "memoria"}
        resposta = self.ia.responder(self._contexto(conversa, pergunta))
        if resposta.intencao == Intencao.RESPONDER and resposta.texto:
            return {**vazio, "texto": resposta.texto, "fontes": list(resposta.fontes), "origem": resposta.origem}
        return {**vazio, "aviso": "A base de conhecimento não cobre esta pergunta. Responda você: depois a "
                                  "resposta aparece como sugestão em “Sem resposta” para ensinar a IA."}

    def resumo_da_conversa(self, conversa_id: int) -> dict:
        """Resumo para quem vai assumir (ou receber uma transferência)."""
        conversa = self._buscar(conversa_id)
        return copiloto.resumir(self.ia, self.sessao, conversa, self.relogio(), self.perfil.rotulos,
                                self.cfg.fuso_horario, self.perfil.nome)

    # ------------------------------------------------------------------ agenda

    def _servico(self, conversa: Conversa) -> str:
        interesse = conversa.lead.interesse
        return self.perfil.rotulos.get(interesse, "Avaliação") if interesse else "Avaliação"

    def _oferecer_horarios(self, conversa: Conversa, aviso: str = "") -> None:
        livres = agenda.horarios_livres(self.sessao, self.perfil, self.relogio(), self.cfg.fuso_horario)
        if not livres:
            self._bot_texto(conversa, "Não achei horário livre na agenda dos próximos dias. "
                                      "Vou te passar para a recepção encontrar um encaixe. 🙏")
            self._enviar_para_fila(conversa, M.CLIENTE_PEDIU_HUMANO)
            return
        opcoes = [{"id": f"agenda_{int(h.timestamp())}", "titulo": agenda.rotulo_curto(h, self.cfg.fuso_horario),
                   "descricao": self._servico(conversa)} for h in livres]
        opcoes.append({**OPCAO_HUMANO, "titulo": "Outro horário", "descricao": "Combinar com a recepção"})
        self._registrar(self.mensageiro.enviar_lista(
            conversa, f"{aviso}Estes são os próximos horários livres para *{self._servico(conversa)}*. "
                      "É só escolher um:", opcoes))

    def _marcar_pelo_whatsapp(self, conversa: Conversa, opcao_id: str) -> None:
        try:
            inicio = datetime.fromtimestamp(int(opcao_id.removeprefix("agenda_")), tz=UTC)
            marcado = agenda.marcar(self.sessao, self.perfil, conversa.lead, conversa, inicio,
                                    self._servico(conversa), "Assistente virtual", self.relogio, self.cfg.fuso_horario)
        except (ValueError, agenda.HorarioIndisponivel):
            self._oferecer_horarios(conversa, aviso="Esse horário não está mais livre. 😕 ")
            return
        self._agenda_alterada = True
        nome = f", {conversa.lead.nome.split()[0]}" if conversa.lead.nome else ""
        self._bot_texto(conversa, f"Pronto{nome}! ✅ Sua *{marcado.servico}* ficou marcada para "
                                  f"*{agenda.descrever(marcado.inicio, self.cfg.fuso_horario)}*.\n"
                                  "Chegue 10 minutos antes. Se precisar remarcar, é só avisar por aqui.")

    def marcar_pelo_painel(self, conversa_id: int, quem: Atendente, inicio: datetime, servico: str | None = None):
        """A equipe marca pelo painel; o paciente recebe a confirmação no WhatsApp, em nome de quem marcou."""
        conversa = self._buscar(conversa_id)
        marcado = agenda.marcar(self.sessao, self.perfil, conversa.lead, conversa, inicio,
                                servico or self._servico(conversa), quem.nome, self.relogio, self.cfg.fuso_horario)
        self._agenda_alterada = True
        self._registrar(self.mensageiro.enviar_texto(
            conversa, f"Agendado! ✅ *{marcado.servico}* em "
                      f"*{agenda.descrever(marcado.inicio, self.cfg.fuso_horario)}*. "
                      "Chegue 10 minutos antes. Qualquer coisa, é só chamar por aqui.",
            autor=AutorMensagem.ATENDENTE, nome_autor=quem.nome,
        ))
        self._confirmar()
        return marcado

    def _titulo_da_opcao(self, conversa: Conversa, opcao_id: str | None) -> str:
        """O cliente tocou num botão: guarda o título que ele viu, como o WhatsApp faz."""
        ultimas = self.sessao.scalars(
            select(Mensagem).where(Mensagem.conversa_id == conversa.id, Mensagem.opcoes.is_not(None))
            .order_by(Mensagem.id.desc()).limit(5)
        ).all()
        for mensagem in ultimas:
            for opcao in mensagem.opcoes or []:
                if opcao["id"] == opcao_id:
                    return opcao["titulo"]
        return opcao_id or ""

    def _registrar_pendencia(self, texto: str, telefone: str) -> None:
        """Vira tarefa na base de conhecimento ("ensine a IA a responder isto"), sem repetir a mesma pergunta."""
        chave = memoria.chave_da_pergunta(texto)
        abertas = self.sessao.scalars(
            select(PerguntaPendente.texto).where(PerguntaPendente.resolvida.is_(False),
                                                 PerguntaPendente.motivo == "SEM_RESPOSTA")
        ).all()
        if chave and any(memoria.chave_da_pergunta(t) == chave for t in abertas):
            return
        self.sessao.add(PerguntaPendente(texto=texto, telefone=telefone, criado_em=self.relogio()))

    def _limpar_atendimento(self, conversa: Conversa) -> None:
        conversa.atendente_id, conversa.atendente, conversa.atribuida_em = None, None, None
        self._equipe_alterada = True
        conversa.entrou_fila_em = None
        conversa.motivo_fila = None
        conversa.tentativas_sem_resposta = 0
        conversa.nao_lidas = 0

    def _bot_texto(self, conversa: Conversa, texto: str) -> None:
        self._registrar(self.mensageiro.enviar_texto(conversa, texto, origem="regra"))

    def _bot_botoes(self, conversa: Conversa, texto: str, opcoes: list[dict]) -> None:
        self._registrar(self.mensageiro.enviar_botoes(conversa, texto, opcoes))

    def _registrar(self, mensagem: Mensagem) -> None:
        self._mensagens_novas.append(mensagem)
        conversa = self.sessao.get(Conversa, mensagem.conversa_id)
        if conversa is not None:
            self._conversas_alteradas[conversa.id] = conversa

    def _confirmar(self) -> None:
        """Commit e, só depois, avisa painel e simulador (nunca publica algo que deu rollback)."""
        self.sessao.commit()
        for mensagem in self._mensagens_novas:
            conversa = self._conversas_alteradas.get(mensagem.conversa_id)
            self.central.publicar({
                "tipo": "mensagem",
                "telefone": conversa.telefone if conversa else None,
                "mensagem": MensagemOut.model_validate(mensagem).model_dump(mode="json", by_alias=True),
            })
        for conversa in self._conversas_alteradas.values():
            self.central.publicar({
                "tipo": "conversa",
                "conversa": self.resumo(conversa).model_dump(mode="json", by_alias=True),
            })
        if self._equipe_alterada:
            self.central.publicar({"tipo": "equipe"})  # status, carga e filas mudaram
        if self._agenda_alterada:
            self.central.publicar({"tipo": "agenda"})
        self._mensagens_novas.clear()
        self._conversas_alteradas.clear()
        self._equipe_alterada = False
        self._agenda_alterada = False


def _mesmo_nome(atual: str | None, dito: str) -> bool:
    """'Juliana' dito na conversa não substitui 'Juliana Prado' do perfil, mas 'Ju' -> 'Juliana' sim."""
    return bool(atual) and atual.lower().startswith(dito.lower())
