import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.dependencias import ConfigDep, obter_ia
from app.dominio import horario
from app.dominio.leads import INTERESSES, StatusLead
from app.tempo_real import central

rotas = APIRouter(prefix="/api", tags=["sistema"])


@rotas.get("/config")
def config(cfg: ConfigDep):
    """Dados que o frontend precisa: nome da loja, atendentes, provedor de IA ativo."""
    return {
        "nomeLoja": cfg.nome_loja,
        "provedorIa": obter_ia().nome,
        "modeloIa": cfg.groq_modelo if obter_ia().nome == "groq" else None,
        "modeloSimples": cfg.groq_modelo_simples if obter_ia().nome == "groq" else None,
        "modelosProva": ["simulado", *(cfg.groq_modelos_prova if cfg.groq_api_key else [])],
        "atendentes": cfg.atendentes,
        "interesses": INTERESSES,
        "statusLead": [s.value for s in StatusLead],
        "horarioAtendimento": horario.DESCRICAO,
    }


@rotas.get("/saude")
def saude():
    return {"status": "ok"}


@rotas.websocket("/ws")
async def tempo_real(ws: WebSocket):
    """Canal único de eventos: {tipo: mensagem | conversa | conversa_removida | lead, ...}."""
    await ws.accept()
    fila = central.inscrever()
    try:
        while True:
            evento = await fila.get()
            await ws.send_json(evento)
    except (WebSocketDisconnect, asyncio.CancelledError, RuntimeError):
        pass
    finally:
        central.cancelar(fila)
