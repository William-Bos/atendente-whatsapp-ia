"""Treinamento da IA além da base de conhecimento: orientações da equipe e agenda de consultas."""

from datetime import timedelta

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.dependencias import AtendimentoDep, ConfigDep, GestorDep, RelogioDep, SessaoDep, UsuarioDep
from app.models import Agendamento, Fila, Orientacao
from app.schemas import (
    AgendamentoOut,
    AgendarIn,
    OrientacaoIn,
    OrientacaoOut,
    StatusAgendamentoIn,
)
from app.servicos import agenda, desempenho_ia, negocio, orientacoes
from app.tempo_real import central

rotas = APIRouter(prefix="/api", tags=["IA e agenda"])


# ------------------------------------------------------------------ orientações

@rotas.get("/orientacoes", response_model=list[OrientacaoOut])
def listar_orientacoes(sessao: SessaoDep, _: UsuarioDep):
    return orientacoes.publicadas(sessao, incluir_rascunhos=True)


def _salvar(sessao, corpo: OrientacaoIn, orientacao: Orientacao) -> Orientacao:
    if corpo.fila_id is not None and sessao.get(Fila, corpo.fila_id) is None:
        raise HTTPException(422, "Fila não encontrada.")
    gatilhos = orientacoes.limpar_gatilhos(corpo.gatilhos)
    if corpo.fila_id and not gatilhos:
        raise HTTPException(422, "Para encaminhar para uma fila, diga as palavras que disparam a orientação.")
    orientacao.titulo, orientacao.instrucao = corpo.titulo.strip(), corpo.instrucao.strip()
    orientacao.gatilhos, orientacao.fila_id, orientacao.ativa = gatilhos, corpo.fila_id, corpo.ativa
    sessao.add(orientacao)
    sessao.commit()
    sessao.refresh(orientacao)
    return orientacao


@rotas.post("/orientacoes", response_model=OrientacaoOut, status_code=201)
def criar_orientacao(corpo: OrientacaoIn, sessao: SessaoDep, _: GestorDep):
    return _salvar(sessao, corpo, Orientacao(usos=0))


@rotas.put("/orientacoes/{orientacao_id}", response_model=OrientacaoOut)
def editar_orientacao(orientacao_id: int, corpo: OrientacaoIn, sessao: SessaoDep, _: GestorDep):
    orientacao = sessao.get(Orientacao, orientacao_id)
    if orientacao is None:
        raise HTTPException(404, "Orientação não encontrada.")
    return _salvar(sessao, corpo, orientacao)


@rotas.delete("/orientacoes/{orientacao_id}", status_code=204)
def apagar_orientacao(orientacao_id: int, sessao: SessaoDep, _: GestorDep):
    orientacao = sessao.get(Orientacao, orientacao_id)
    if orientacao is None:
        raise HTTPException(404, "Orientação não encontrada.")
    sessao.delete(orientacao)
    sessao.commit()


# ------------------------------------------------------------------ agenda

@rotas.get("/agenda", response_model=list[AgendamentoOut])
def listar_agenda(sessao: SessaoDep, relogio: RelogioDep, _: UsuarioDep, dias: int = 7, passados: int = 0,
                  lead_id: int | None = None):
    agora = relogio()
    consulta = select(Agendamento).order_by(Agendamento.inicio)
    if lead_id:
        consulta = consulta.where(Agendamento.lead_id == lead_id)
    else:
        inicio = (agora - timedelta(days=passados)).replace(hour=0, minute=0, second=0, microsecond=0)
        consulta = consulta.where(Agendamento.inicio >= inicio, Agendamento.inicio < agora + timedelta(days=dias))
    return sessao.scalars(consulta).all()


@rotas.get("/agenda/livres")
def horarios_livres(sessao: SessaoDep, cfg: ConfigDep, relogio: RelogioDep, _: UsuarioDep,
                    quantidade: int = 12) -> list[dict]:
    perfil = negocio.carregar(sessao)
    livres = agenda.horarios_livres(sessao, perfil, relogio(), cfg.fuso_horario, min(quantidade, 40))
    return [{"inicio": h.isoformat(), "rotulo": agenda.rotulo_curto(h, cfg.fuso_horario)} for h in livres]


@rotas.post("/agenda", response_model=AgendamentoOut, status_code=201)
def marcar(corpo: AgendarIn, atendimento: AtendimentoDep, usuario: UsuarioDep):
    try:
        return atendimento.marcar_pelo_painel(corpo.conversa_id, usuario, corpo.inicio, corpo.servico)
    except agenda.HorarioIndisponivel as erro:
        raise HTTPException(409, str(erro)) from erro


@rotas.patch("/agenda/{agendamento_id}", response_model=AgendamentoOut)
def mudar_status(agendamento_id: int, corpo: StatusAgendamentoIn, sessao: SessaoDep, _: UsuarioDep):
    marcado = sessao.get(Agendamento, agendamento_id)
    if marcado is None:
        raise HTTPException(404, "Consulta não encontrada.")
    marcado.status = corpo.status
    sessao.commit()
    central.publicar({"tipo": "agenda"})
    return marcado




# ------------------------------------------------------------------ desempenho

@rotas.get("/ia/desempenho")
def desempenho(sessao: SessaoDep, cfg: ConfigDep, relogio: RelogioDep, _: UsuarioDep, dias: int = 7) -> dict:
    return desempenho_ia.calcular(sessao, relogio(), cfg.fuso_horario, max(1, min(dias, 30)))
