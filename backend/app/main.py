import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import obter_configuracoes
from app.dominio.estados import TransicaoInvalida
from app.rotas import conversas, faqs, leads, negocio, prova, simulador, sistema, treinamento
from app.servicos.atendimento import ConversaNaoEncontrada, OperacaoNaoPermitida
from app.tempo_real import central

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    central.iniciar(asyncio.get_running_loop())
    yield


app = FastAPI(
    title="Atendente de WhatsApp com IA (demonstração)",
    description="IA responde perguntas frequentes, registra leads e passa para um atendente humano. "
    "Projeto de portfólio com empresa fictícia e WhatsApp simulado.",
    version="1.0.0",
    lifespan=ciclo_de_vida,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=obter_configuracoes().cors_origens,
    allow_methods=["*"],
    allow_headers=["*"],
)

for modulo in (simulador, conversas, leads, faqs, treinamento, prova, negocio, sistema):
    app.include_router(modulo.rotas)


def _problema(status: int, titulo: str, detalhe: str) -> JSONResponse:
    return JSONResponse(
        {"title": titulo, "status": status, "detail": detalhe},
        status_code=status,
        media_type="application/problem+json",
    )


@app.exception_handler(ConversaNaoEncontrada)
async def _nao_encontrada(_: Request, erro: ConversaNaoEncontrada):
    return _problema(404, "Não encontrado", str(erro))


@app.exception_handler(OperacaoNaoPermitida)
async def _nao_permitida(_: Request, erro: OperacaoNaoPermitida):
    return _problema(409, "Operação não permitida", str(erro))


@app.exception_handler(TransicaoInvalida)
async def _transicao(_: Request, erro: TransicaoInvalida):
    return _problema(409, "Mudança de estado inválida", str(erro))
