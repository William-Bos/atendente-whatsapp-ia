import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import obter_configuracoes
from app.dependencias import obter_usuario
from app.dominio.estados import TransicaoInvalida
from app.rotas import auth, conversas, equipe, faqs, ia, leads, negocio, prova, simulador, sistema, treinamento
from app.servicos.atendimento import ConversaNaoEncontrada, OperacaoNaoPermitida
from app.servicos.operacao import DadosInvalidos
from app.tempo_real import central

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    central.iniciar(asyncio.get_running_loop())
    yield


app = FastAPI(
    title="Central de atendimento no WhatsApp com IA",
    description="IA treinada com a base de conhecimento responde os pacientes; filas por setor, distribuição "
    "automática, transferências, etiquetas e notas internas para a equipe.",
    version="2.0.0",
    lifespan=ciclo_de_vida,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=obter_configuracoes().cors_origens,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simulador (faz o papel do WhatsApp do cliente), login e /api/config ficam abertos; o resto exige login
for modulo in (simulador, auth, sistema):
    app.include_router(modulo.rotas)
for modulo in (conversas, equipe, ia, leads, faqs, treinamento, prova, negocio):
    app.include_router(modulo.rotas, dependencies=[Depends(obter_usuario)])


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


@app.exception_handler(DadosInvalidos)
async def _dados_invalidos(_: Request, erro: DadosInvalidos):
    return _problema(422, "Dados inválidos", str(erro))
