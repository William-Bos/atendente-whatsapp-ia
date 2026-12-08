import logging

from app.config import Configuracoes
from app.ia.base import ContextoIA, ErroProvedorIA, ProvedorIA, RespostaIA
from app.ia.groq import ProvedorGroq
from app.ia.simulado import ProvedorSimulado

log = logging.getLogger(__name__)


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


def criar_provedor(cfg: Configuracoes) -> ProvedorIA:
    if cfg.provedor_efetivo == "groq":
        if not cfg.groq_api_key:
            raise RuntimeError("IA_PROVEDOR=groq exige GROQ_API_KEY.")
        groq = ProvedorGroq(cfg.groq_api_key, cfg.groq_modelo, cfg.groq_url, cfg.groq_timeout_segundos)
        return ProvedorComReserva(groq, ProvedorSimulado())
    return ProvedorSimulado()
