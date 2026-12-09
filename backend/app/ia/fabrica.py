"""Monta o provedor de IA a partir da configuração: roteamento entre modelos e reservas."""

import logging
from dataclasses import dataclass

from app.config import Configuracoes
from app.ia.base import ContextoIA, ErroProvedorIA, ProvedorIA, RespostaIA, TrocaMensagem
from app.ia.groq import ProvedorGroq
from app.ia.simulado import ProvedorSimulado, melhor_faq
from app.ia.texto import normalizar

log = logging.getLogger(__name__)

MAX_PALAVRAS_SIMPLES = 12


class ProvedorComReserva:
    """Tenta o provedor principal; se ele falhar, responde com o reserva e registra o erro.

    Assim uma queda da Groq não deixa o cliente sem resposta.
    """

    def __init__(self, principal: ProvedorIA, reserva: ProvedorIA):
        self.principal = principal
        self.reserva = reserva
        self.nome = principal.nome
        self.falhas = 0

    def responder(self, contexto: ContextoIA) -> RespostaIA:
        try:
            return self.principal.responder(contexto)
        except ErroProvedorIA as erro:
            self.falhas += 1
            log.warning("Provedor %s falhou, usando %s: %s", self.principal.nome, self.reserva.nome, erro)
            return self.reserva.responder(contexto)

    def resumir(self, historico: list[TrocaMensagem], nome_loja: str) -> str:
        """Resumo usa o modelo grande (entende melhor a conversa toda); o pequeno é a reserva."""
        for provedor in (self.grande, self.pequeno):
            resumidor = getattr(provedor, "resumir", None)
            if resumidor is None:
                continue
            try:
                return resumidor(historico, nome_loja)
            except ErroProvedorIA as erro:
                self.falhas += 1
                log.warning("Resumo com %s falhou: %s", getattr(provedor, "modelo", provedor.nome), erro)
        raise ErroProvedorIA("Nenhum modelo conseguiu resumir.")


def pergunta_simples(contexto: ContextoIA) -> bool:
    """Curta e com resposta clara na base (pergunta frequente ou trecho que cobre quase tudo)."""
    if len(normalizar(contexto.mensagem).split()) > MAX_PALAVRAS_SIMPLES:
        return False
    faq, pontos = melhor_faq(normalizar(contexto.mensagem), contexto)
    trecho_forte = any(t.cobertura >= 0.75 and t.termos_encontrados >= 2 for t in contexto.trechos)
    return (faq is not None and pontos >= 1) or trecho_forte


@dataclass
class Rota:
    simples: bool
    ordem: list[str]


class ProvedorRoteado:
    """Escolhe o modelo pela dificuldade da pergunta e cai para o próximo se um falhar.

    Pergunta simples: modelo pequeno primeiro (rápido e barato), grande como reserva.
    Pergunta difícil: modelo grande primeiro, pequeno como reserva. Por último, o simulado.
    """

    nome = "groq"

    def __init__(self, pequeno: ProvedorIA, grande: ProvedorIA, reserva: ProvedorIA):
        self.pequeno, self.grande, self.reserva = pequeno, grande, reserva
        self.falhas = 0
        self.ultima_rota: Rota | None = None

    def responder(self, contexto: ContextoIA) -> RespostaIA:
        simples = pergunta_simples(contexto)
        candidatos = [self.pequeno, self.grande] if simples else [self.grande, self.pequeno]
        self.ultima_rota = Rota(simples, [getattr(c, "modelo", c.nome) for c in candidatos])
        for provedor in candidatos:
            try:
                return provedor.responder(contexto)
            except ErroProvedorIA as erro:
                self.falhas += 1
                log.warning("Modelo %s falhou: %s", getattr(provedor, "modelo", provedor.nome), erro)
        return self.reserva.responder(contexto)


def criar_groq(cfg: Configuracoes, modelo: str) -> ProvedorGroq:
    if not cfg.groq_api_key:
        raise RuntimeError("IA_PROVEDOR=groq exige GROQ_API_KEY.")
    return ProvedorGroq(cfg.groq_api_key, modelo, cfg.groq_url, cfg.groq_timeout_segundos)


def criar_provedor(cfg: Configuracoes) -> ProvedorIA:
    if cfg.provedor_efetivo == "groq":
        return ProvedorRoteado(
            pequeno=criar_groq(cfg, cfg.groq_modelo_simples),
            grande=criar_groq(cfg, cfg.groq_modelo),
            reserva=ProvedorSimulado(),
        )
    return ProvedorSimulado()


def provedores_para_prova(cfg: Configuracoes) -> list[tuple[str, ProvedorIA]]:
    """Cada modelo sozinho (sem reserva), para a falha contar como erro na prova."""
    provedores: list[tuple[str, ProvedorIA]] = [("simulado", ProvedorSimulado())]
    if cfg.groq_api_key:
        provedores += [(modelo, criar_groq(cfg, modelo)) for modelo in cfg.groq_modelos_prova]
    return provedores
