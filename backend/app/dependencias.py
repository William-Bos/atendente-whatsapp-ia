from collections.abc import Callable
from datetime import UTC, datetime
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.config import Configuracoes, obter_configuracoes
from app.db import obter_sessao
from app.ia.base import ProvedorIA
from app.ia.fabrica import criar_provedor
from app.servicos.atendimento import Atendimento
from app.tempo_real import central


def agora_utc() -> datetime:
    return datetime.now(UTC)


def obter_relogio() -> Callable[[], datetime]:
    return agora_utc


@lru_cache
def obter_ia() -> ProvedorIA:
    return criar_provedor(obter_configuracoes())


SessaoDep = Annotated[Session, Depends(obter_sessao)]
ConfigDep = Annotated[Configuracoes, Depends(obter_configuracoes)]
RelogioDep = Annotated[Callable[[], datetime], Depends(obter_relogio)]


def obter_atendimento(
    sessao: SessaoDep, cfg: ConfigDep, relogio: RelogioDep, ia: Annotated[ProvedorIA, Depends(obter_ia)]
) -> Atendimento:
    return Atendimento(sessao, ia, cfg, relogio, central)


AtendimentoDep = Annotated[Atendimento, Depends(obter_atendimento)]
