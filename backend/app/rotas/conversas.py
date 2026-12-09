"""Painel de atendimento: caixas de entrada, assumir, responder, transferir, etiquetar e encerrar."""

from typing import Literal

from fastapi import APIRouter, HTTPException
from sqlalchemy import case, func, or_, select

from app.dependencias import AtendimentoDep, SessaoDep, UsuarioDep
from app.dominio.estados import EstadoConversa as E
from app.models import Atendente, Conversa, EventoConversa, Lead, Mensagem, conversa_etiqueta
from app.schemas import (
    AvaliacaoIn,
    ConversaDetalhe,
    ConversaResumo,
    EncerrarIn,
    EtiquetasConversaIn,
    MensagemAtendenteIn,
    MensagemOut,
    TransferenciaIn,
)
from app.servicos.atendimento import Atendimento

rotas = APIRouter(prefix="/api/conversas", tags=["atendimento"])

Caixa = Literal["minhas", "fila", "ia", "todas", "encerradas"]


def montar_detalhe(sessao, atendimento: Atendimento, conversa: Conversa, interno: bool = True) -> ConversaDetalhe:
    consulta = select(Mensagem).where(Mensagem.conversa_id == conversa.id).order_by(Mensagem.id)
    if not interno:  # o cliente nunca vê notas internas
        consulta = consulta.where(Mensagem.autor.not_in(["NOTA", "SISTEMA"]))
    mensagens = sessao.scalars(consulta).all()
    eventos = sessao.scalars(
        select(EventoConversa).where(EventoConversa.conversa_id == conversa.id).order_by(EventoConversa.id)
    ).all() if interno else []
    resumo = atendimento.resumo(conversa)
    return ConversaDetalhe(
        **resumo.model_dump(),
        mensagens=[MensagemOut.model_validate(m) for m in mensagens],
        eventos=eventos,
    )


def _filtro_caixa(caixa: Caixa, usuario: Atendente):
    match caixa:
        case "minhas":
            return (Conversa.estado == E.HUMANO) & (Conversa.atendente_id == usuario.id)
        case "fila":
            filtro = Conversa.estado == E.FILA
            if usuario.papel != "GESTOR":
                filtro &= Conversa.fila_id.in_([f.id for f in usuario.filas])
            return filtro
        case "ia":
            return Conversa.estado == E.BOT
        case "encerradas":
            return Conversa.estado == E.ENCERRADA
        case _:
            return Conversa.estado.in_([E.FILA, E.HUMANO, E.BOT])


@rotas.get("", response_model=list[ConversaResumo])
def listar(sessao: SessaoDep, atendimento: AtendimentoDep, usuario: UsuarioDep, caixa: Caixa = "todas",
           fila_id: int | None = None, etiqueta_id: int | None = None, atendente_id: int | None = None,
           busca: str | None = None, limite: int = 200):
    """Fila primeiro (por ordem de chegada), depois em atendimento, com a IA e encerradas."""
    ordem_estado = case({E.FILA: 0, E.HUMANO: 1, E.BOT: 2}, value=Conversa.estado, else_=3)
    consulta = select(Conversa).where(_filtro_caixa(caixa, usuario)).order_by(
        ordem_estado, Conversa.entrou_fila_em.asc().nulls_last(), Conversa.ultima_mensagem_em.desc().nulls_last()
    ).limit(min(limite, 500))
    if fila_id:
        consulta = consulta.where(Conversa.fila_id == fila_id)
    if atendente_id:
        consulta = consulta.where(Conversa.atendente_id == atendente_id)
    if etiqueta_id:
        consulta = consulta.where(Conversa.id.in_(
            select(conversa_etiqueta.c.conversa_id).where(conversa_etiqueta.c.etiqueta_id == etiqueta_id)))
    if busca and busca.strip():
        termo = f"%{busca.strip()}%"
        consulta = consulta.join(Lead, Lead.id == Conversa.lead_id).where(
            or_(Lead.nome.ilike(termo), Conversa.telefone.like(termo)))
    return [atendimento.resumo(c) for c in sessao.scalars(consulta).unique().all()]


@rotas.get("/contagem")
def contagem(sessao: SessaoDep, usuario: UsuarioDep) -> dict[str, int]:
    """Números das abas da caixa de entrada."""
    return {
        caixa: sessao.scalar(select(func.count()).select_from(Conversa).where(_filtro_caixa(caixa, usuario))) or 0
        for caixa in ("minhas", "fila", "ia", "todas")
    }


@rotas.get("/{conversa_id}", response_model=ConversaDetalhe)
def detalhar(conversa_id: int, sessao: SessaoDep, atendimento: AtendimentoDep, _: UsuarioDep):
    conversa = sessao.get(Conversa, conversa_id)
    if conversa is None:
        raise HTTPException(404, "Conversa não encontrada.")
    return montar_detalhe(sessao, atendimento, conversa)


@rotas.post("/proxima/assumir", response_model=ConversaResumo)
def assumir_proxima(atendimento: AtendimentoDep, usuario: UsuarioDep):
    return atendimento.resumo(atendimento.assumir_proxima(usuario))


@rotas.post("/{conversa_id}/assumir", response_model=ConversaResumo)
def assumir(conversa_id: int, atendimento: AtendimentoDep, usuario: UsuarioDep):
    return atendimento.resumo(atendimento.assumir(conversa_id, usuario))


@rotas.post("/{conversa_id}/transferir", response_model=ConversaResumo)
def transferir(conversa_id: int, corpo: TransferenciaIn, atendimento: AtendimentoDep, usuario: UsuarioDep):
    """Para outra fila (volta a esperar e entra na distribuição) ou direto para uma pessoa."""
    return atendimento.resumo(
        atendimento.transferir(conversa_id, usuario, corpo.fila_id, corpo.atendente_id, corpo.nota))


@rotas.post("/{conversa_id}/mensagens", response_model=MensagemOut, status_code=201)
def responder(conversa_id: int, corpo: MensagemAtendenteIn, atendimento: AtendimentoDep, usuario: UsuarioDep):
    return atendimento.responder_como_atendente(conversa_id, usuario, corpo.texto)


@rotas.post("/{conversa_id}/notas", response_model=MensagemOut, status_code=201)
def nota(conversa_id: int, corpo: MensagemAtendenteIn, atendimento: AtendimentoDep, usuario: UsuarioDep):
    """Nota interna: só a equipe vê."""
    return atendimento.nota_interna(conversa_id, usuario, corpo.texto)


@rotas.put("/{conversa_id}/etiquetas", response_model=ConversaResumo)
def etiquetas(conversa_id: int, corpo: EtiquetasConversaIn, atendimento: AtendimentoDep, _: UsuarioDep):
    return atendimento.resumo(atendimento.definir_etiquetas(conversa_id, corpo.etiqueta_ids))


@rotas.post("/{conversa_id}/devolver", response_model=ConversaResumo)
def devolver(conversa_id: int, atendimento: AtendimentoDep, usuario: UsuarioDep):
    return atendimento.resumo(atendimento.devolver_para_ia(conversa_id, usuario))


@rotas.post("/{conversa_id}/encerrar", response_model=ConversaResumo)
def encerrar(conversa_id: int, corpo: EncerrarIn, atendimento: AtendimentoDep, usuario: UsuarioDep):
    return atendimento.resumo(atendimento.encerrar(conversa_id, usuario, corpo.motivo, corpo.observacao))


@rotas.post("/{conversa_id}/mensagens/{mensagem_id}/avaliar", response_model=MensagemOut)
def avaliar(conversa_id: int, mensagem_id: int, corpo: AvaliacaoIn, atendimento: AtendimentoDep, usuario: UsuarioDep):
    """Certo/errado numa resposta da IA: a certa vira memória, a errada vira pendência (ou a correção vira memória)."""
    mensagem = atendimento.avaliar_resposta(mensagem_id, corpo.avaliacao, usuario.nome, corpo.correcao)
    if mensagem.conversa_id != conversa_id:
        raise HTTPException(404, "Mensagem não pertence a esta conversa.")
    return mensagem


@rotas.post("/{conversa_id}/lida", response_model=ConversaResumo)
def marcar_lida(conversa_id: int, atendimento: AtendimentoDep, _: UsuarioDep):
    return atendimento.resumo(atendimento.marcar_como_lida(conversa_id))


@rotas.post("/{conversa_id}/copiloto/sugestao")
def sugestao_de_resposta(conversa_id: int, atendimento: AtendimentoDep, _: UsuarioDep) -> dict:
    """Copiloto: rascunho para a última pergunta do paciente. Quem atende revisa antes de enviar."""
    return atendimento.sugerir_resposta(conversa_id)


@rotas.post("/{conversa_id}/copiloto/resumo")
def resumo_da_conversa(conversa_id: int, atendimento: AtendimentoDep, _: UsuarioDep) -> dict:
    return atendimento.resumo_da_conversa(conversa_id)
