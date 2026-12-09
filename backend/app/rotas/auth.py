"""Login do painel: e-mail e senha viram um token de sessão."""

from datetime import timedelta

from fastapi import APIRouter, Header, HTTPException
from sqlalchemy import delete, func, select

from app.dependencias import AtendimentoDep, ConfigDep, RelogioDep, SessaoDep, UsuarioDep
from app.models import Atendente, SessaoLogin
from app.schemas import AtendenteOut, EntrarIn, SessaoOut, StatusIn
from app.servicos import operacao, seguranca

rotas = APIRouter(prefix="/api/auth", tags=["login"])


def atendente_out(sessao, atendente: Atendente) -> AtendenteOut:
    saida = AtendenteOut.model_validate(atendente)
    saida.carga = operacao.carga(sessao, atendente.id)
    return saida


@rotas.post("/entrar", response_model=SessaoOut)
def entrar(corpo: EntrarIn, sessao: SessaoDep, cfg: ConfigDep, relogio: RelogioDep):
    atendente = sessao.scalar(select(Atendente).where(func.lower(Atendente.email) == corpo.email.strip().lower()))
    if atendente is None or not atendente.ativo or not seguranca.conferir(corpo.senha, atendente.senha_hash):
        raise HTTPException(401, "E-mail ou senha incorretos.")
    agora = relogio()
    sessao.execute(delete(SessaoLogin).where(SessaoLogin.expira_em <= agora))
    token = seguranca.novo_token()
    sessao.add(SessaoLogin(token_hash=seguranca.hash_do_token(token), atendente_id=atendente.id, criado_em=agora,
                           expira_em=agora + timedelta(hours=cfg.sessao_horas)))
    sessao.commit()
    return SessaoOut(token=token, atendente=atendente_out(sessao, atendente))


@rotas.get("/eu", response_model=AtendenteOut)
def eu(usuario: UsuarioDep, sessao: SessaoDep):
    return atendente_out(sessao, usuario)


@rotas.put("/eu/status", response_model=AtendenteOut)
def meu_status(corpo: StatusIn, usuario: UsuarioDep, atendimento: AtendimentoDep, sessao: SessaoDep):
    atendimento.mudar_status(usuario, corpo.status)
    return atendente_out(sessao, usuario)


@rotas.post("/sair", status_code=204)
def sair(usuario: UsuarioDep, sessao: SessaoDep, atendimento: AtendimentoDep,
         authorization: str | None = Header(default=None)):
    token = (authorization or "").removeprefix("Bearer ").strip()
    sessao.execute(delete(SessaoLogin).where(SessaoLogin.token_hash == seguranca.hash_do_token(token)))
    outras = sessao.scalar(select(func.count()).select_from(SessaoLogin).where(
        SessaoLogin.atendente_id == usuario.id))
    if not outras:  # saiu de todos os lugares: para de receber conversas
        atendimento.mudar_status(usuario, "OFFLINE")
    else:
        sessao.commit()
