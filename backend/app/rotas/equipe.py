"""Estrutura do atendimento: equipe, filas, etiquetas e respostas rápidas.

Todo mundo logado consulta; só o gestor cria, edita e apaga.
"""

from datetime import datetime

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app.dependencias import AtendimentoDep, GestorDep, SessaoDep, UsuarioDep
from app.dominio.estados import EstadoConversa as E
from app.models import Atendente, Conversa, Etiqueta, Fila, RespostaRapida, atendente_fila, conversa_etiqueta
from app.rotas.auth import atendente_out
from app.schemas import (
    AtendenteIn,
    AtendenteOut,
    EtiquetaIn,
    EtiquetaOut,
    FilaIn,
    FilaOut,
    RespostaRapidaIn,
    RespostaRapidaOut,
    StatusIn,
)
from app.servicos import operacao
from app.tempo_real import central

rotas = APIRouter(prefix="/api", tags=["equipe e filas"])


def _avisar() -> None:
    central.publicar({"tipo": "equipe"})


def _obter(sessao, modelo, id_: int, nome: str):
    objeto = sessao.get(modelo, id_)
    if objeto is None:
        raise HTTPException(404, f"{nome} não encontrada.")
    return objeto


# ------------------------------------------------------------------ equipe

@rotas.get("/equipe", response_model=list[AtendenteOut])
def listar_equipe(sessao: SessaoDep, _: UsuarioDep):
    equipe = sessao.scalars(select(Atendente).order_by(Atendente.ativo.desc(), Atendente.nome)).all()
    return [atendente_out(sessao, a) for a in equipe]


@rotas.post("/equipe", response_model=AtendenteOut, status_code=201)
def criar_atendente(corpo: AtendenteIn, sessao: SessaoDep, _: GestorDep):
    atendente = operacao.salvar_atendente(sessao, corpo.model_dump())
    sessao.commit()
    _avisar()
    return atendente_out(sessao, atendente)


@rotas.put("/equipe/{atendente_id}", response_model=AtendenteOut)
def editar_atendente(atendente_id: int, corpo: AtendenteIn, sessao: SessaoDep, atendimento: AtendimentoDep,
                     _: GestorDep):
    atendente = _obter(sessao, Atendente, atendente_id, "Pessoa")
    operacao.salvar_atendente(sessao, corpo.model_dump(), atendente)
    atendimento.distribuir()  # limite maior ou fila nova podem liberar conversas que esperavam
    _avisar()
    return atendente_out(sessao, atendente)


@rotas.put("/equipe/{atendente_id}/status", response_model=AtendenteOut)
def status_atendente(atendente_id: int, corpo: StatusIn, sessao: SessaoDep, atendimento: AtendimentoDep,
                     _: GestorDep):
    """O gestor tira de pausa ou deixa offline quem esqueceu de mudar o status."""
    atendente = _obter(sessao, Atendente, atendente_id, "Pessoa")
    atendimento.mudar_status(atendente, corpo.status)
    return atendente_out(sessao, atendente)


# ------------------------------------------------------------------ filas

@rotas.get("/filas", response_model=list[FilaOut])
def listar_filas(sessao: SessaoDep, _: UsuarioDep):
    filas = sessao.scalars(select(Fila).order_by(Fila.ordem, Fila.id)).all()
    contagem = dict(sessao.execute(
        select(Conversa.fila_id, func.count()).where(Conversa.estado == E.FILA).group_by(Conversa.fila_id)).all())
    em_atendimento = dict(sessao.execute(
        select(Conversa.fila_id, func.count()).where(Conversa.estado == E.HUMANO).group_by(Conversa.fila_id)).all())
    mais_antiga: dict[int, datetime] = dict(sessao.execute(
        select(Conversa.fila_id, func.min(Conversa.entrou_fila_em)).where(Conversa.estado == E.FILA)
        .group_by(Conversa.fila_id)).all())
    online = dict(sessao.execute(
        select(atendente_fila.c.fila_id, func.count())
        .join(Atendente, Atendente.id == atendente_fila.c.atendente_id)
        .where(Atendente.status == "ONLINE", Atendente.ativo.is_(True))
        .group_by(atendente_fila.c.fila_id)).all())
    saida = []
    for fila in filas:
        item = FilaOut.model_validate(fila)
        item.aguardando = contagem.get(fila.id, 0)
        item.em_atendimento = em_atendimento.get(fila.id, 0)
        item.online = online.get(fila.id, 0)
        item.espera_mais_antiga = mais_antiga.get(fila.id)
        saida.append(item)
    return saida


@rotas.post("/filas", response_model=FilaOut, status_code=201)
def criar_fila(corpo: FilaIn, sessao: SessaoDep, _: GestorDep):
    fila = operacao.salvar_fila(sessao, corpo.model_dump())
    sessao.commit()
    _avisar()
    return fila


@rotas.put("/filas/{fila_id}", response_model=FilaOut)
def editar_fila(fila_id: int, corpo: FilaIn, sessao: SessaoDep, _: GestorDep):
    fila = operacao.salvar_fila(sessao, corpo.model_dump(), _obter(sessao, Fila, fila_id, "Fila"))
    sessao.commit()
    _avisar()
    return fila


@rotas.delete("/filas/{fila_id}", status_code=204)
def apagar_fila(fila_id: int, sessao: SessaoDep, _: GestorDep):
    operacao.remover_fila(sessao, _obter(sessao, Fila, fila_id, "Fila"))
    sessao.commit()
    _avisar()


# ------------------------------------------------------------------ etiquetas

@rotas.get("/etiquetas", response_model=list[EtiquetaOut])
def listar_etiquetas(sessao: SessaoDep, _: UsuarioDep):
    return sessao.scalars(select(Etiqueta).order_by(Etiqueta.nome)).all()


@rotas.get("/etiquetas/uso")
def uso_etiquetas(sessao: SessaoDep, _: UsuarioDep) -> dict[int, int]:
    """Quantas conversas usam cada etiqueta."""
    return dict(sessao.execute(
        select(conversa_etiqueta.c.etiqueta_id, func.count()).group_by(conversa_etiqueta.c.etiqueta_id)).all())


@rotas.post("/etiquetas", response_model=EtiquetaOut, status_code=201)
def criar_etiqueta(corpo: EtiquetaIn, sessao: SessaoDep, _: GestorDep):
    etiqueta = operacao.salvar_etiqueta(sessao, corpo.model_dump())
    sessao.commit()
    return etiqueta


@rotas.put("/etiquetas/{etiqueta_id}", response_model=EtiquetaOut)
def editar_etiqueta(etiqueta_id: int, corpo: EtiquetaIn, sessao: SessaoDep, _: GestorDep):
    etiqueta = operacao.salvar_etiqueta(sessao, corpo.model_dump(), _obter(sessao, Etiqueta, etiqueta_id, "Etiqueta"))
    sessao.commit()
    return etiqueta


@rotas.delete("/etiquetas/{etiqueta_id}", status_code=204)
def apagar_etiqueta(etiqueta_id: int, sessao: SessaoDep, _: GestorDep):
    sessao.delete(_obter(sessao, Etiqueta, etiqueta_id, "Etiqueta"))
    sessao.commit()


# ------------------------------------------------------------------ respostas rápidas

@rotas.get("/respostas-rapidas", response_model=list[RespostaRapidaOut])
def listar_respostas(sessao: SessaoDep, _: UsuarioDep):
    return sessao.scalars(select(RespostaRapida).order_by(RespostaRapida.atalho)).all()


@rotas.post("/respostas-rapidas", response_model=RespostaRapidaOut, status_code=201)
def criar_resposta(corpo: RespostaRapidaIn, sessao: SessaoDep, _: GestorDep):
    resposta = operacao.salvar_resposta_rapida(sessao, corpo.model_dump())
    sessao.commit()
    return resposta


@rotas.put("/respostas-rapidas/{resposta_id}", response_model=RespostaRapidaOut)
def editar_resposta(resposta_id: int, corpo: RespostaRapidaIn, sessao: SessaoDep, _: GestorDep):
    resposta = operacao.salvar_resposta_rapida(sessao, corpo.model_dump(),
                                               _obter(sessao, RespostaRapida, resposta_id, "Resposta rápida"))
    sessao.commit()
    return resposta


@rotas.delete("/respostas-rapidas/{resposta_id}", status_code=204)
def apagar_resposta(resposta_id: int, sessao: SessaoDep, _: GestorDep):
    sessao.delete(_obter(sessao, RespostaRapida, resposta_id, "Resposta rápida"))
    sessao.commit()
