from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app.dependencias import ConfigDep, RelogioDep, SessaoDep
from app.ia.fabrica import provedores_para_prova
from app.models import MemoriaResposta, RodadaProva
from app.servicos import prova

rotas = APIRouter(prefix="/api/prova", tags=["prova de qualidade"])


def _saida(rodada: RodadaProva) -> dict:
    return {"id": rodada.id, "criadoEm": rodada.criado_em, **rodada.resultado}


@rotas.post("/rodar")
def rodar(sessao: SessaoDep, cfg: ConfigDep, relogio: RelogioDep):
    """Roda as respostas aprovadas em todos os modelos configurados e devolve o placar."""
    ativas = sessao.scalar(select(func.count()).select_from(MemoriaResposta).where(MemoriaResposta.ativa.is_(True)))
    if not ativas:
        raise HTTPException(422, "Aprove algumas respostas antes: elas são o gabarito da prova.")
    return _saida(prova.rodar(sessao, cfg, provedores_para_prova(cfg), relogio))


@rotas.get("/ultima")
def ultima(sessao: SessaoDep):
    rodada = sessao.scalar(select(RodadaProva).order_by(RodadaProva.id.desc()).limit(1))
    return _saida(rodada) if rodada else None
