from collections.abc import Callable
from datetime import UTC, datetime
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Configuracoes, obter_configuracoes
from app.db import obter_sessao
from app.ia.base import ProvedorIA
from app.ia.fabrica import criar_provedor
from app.models import Atendente, SessaoLogin
from app.servicos import seguranca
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


def atendente_do_token(sessao: Session, token: str | None, agora: datetime) -> Atendente | None:
    if not token:
        return None
    login = sessao.get(SessaoLogin, seguranca.hash_do_token(token))
    if login is None or login.expira_em <= agora:
        return None
    atendente = sessao.scalar(select(Atendente).where(Atendente.id == login.atendente_id, Atendente.ativo.is_(True)))
    return atendente


def obter_usuario(sessao: SessaoDep, relogio: RelogioDep, authorization: Annotated[str | None, Header()] = None
                  ) -> Atendente:
    """Quem está usando o painel, pelo token `Authorization: Bearer ...` recebido no login."""
    token = authorization.removeprefix("Bearer ").strip() if authorization else None
    atendente = atendente_do_token(sessao, token, relogio())
    if atendente is None:
        raise HTTPException(401, "Entre com seu e-mail e senha.", headers={"WWW-Authenticate": "Bearer"})
    return atendente


UsuarioDep = Annotated[Atendente, Depends(obter_usuario)]


def exigir_gestor(usuario: UsuarioDep) -> Atendente:
    if usuario.papel != "GESTOR":
        raise HTTPException(403, "Só o gestor pode fazer isso.")
    return usuario


GestorDep = Annotated[Atendente, Depends(exigir_gestor)]
