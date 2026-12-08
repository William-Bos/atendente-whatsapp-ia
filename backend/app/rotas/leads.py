from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.dependencias import ConfigDep, RelogioDep, SessaoDep
from app.dominio.leads import StatusLead
from app.models import Lead
from app.schemas import LeadAtualizacao, LeadOut
from app.servicos import negocio
from app.servicos.metricas import calcular_metricas
from app.tempo_real import central

rotas = APIRouter(prefix="/api", tags=["leads"])


@rotas.get("/leads", response_model=list[LeadOut])
def listar(sessao: SessaoDep, status: StatusLead | None = None, interesse: str | None = None):
    consulta = select(Lead).order_by(Lead.criado_em.desc())
    if status:
        consulta = consulta.where(Lead.status == status)
    if interesse:
        consulta = consulta.where(Lead.interesse == interesse)
    return sessao.scalars(consulta).all()


@rotas.patch("/leads/{lead_id}", response_model=LeadOut)
def atualizar(lead_id: int, corpo: LeadAtualizacao, sessao: SessaoDep):
    lead = sessao.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(404, "Lead não encontrado.")
    dados = corpo.model_dump(exclude_unset=True)
    if "status" in dados and dados["status"] not in StatusLead.__members__:
        raise HTTPException(422, f"Status inválido. Use: {', '.join(StatusLead)}.")
    interesses = negocio.carregar(sessao).rotulos
    if dados.get("interesse") and dados["interesse"] not in interesses:
        raise HTTPException(422, f"Interesse inválido. Use: {', '.join(interesses)}.")
    for campo, valor in dados.items():
        setattr(lead, campo, valor)
    sessao.commit()
    sessao.refresh(lead)
    central.publicar({"tipo": "lead", "lead": LeadOut.model_validate(lead).model_dump(mode="json", by_alias=True)})
    return lead


@rotas.get("/metricas")
def metricas(sessao: SessaoDep, cfg: ConfigDep, relogio: RelogioDep):
    return calcular_metricas(sessao, relogio(), cfg.fuso_horario)
