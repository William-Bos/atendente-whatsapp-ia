import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.db import SessaoLocal
from app.dependencias import ConfigDep, SessaoDep, atendente_do_token, obter_ia, obter_relogio
from app.dominio.leads import StatusLead
from app.dominio.modelos_negocio import MODELO_PADRAO, MODELOS
from app.servicos import negocio
from app.servicos.operacao import MOTIVOS_ENCERRAMENTO
from app.tempo_real import central

rotas = APIRouter(prefix="/api", tags=["sistema"])


@rotas.get("/config")
def config(cfg: ConfigDep, sessao: SessaoDep):
    """Dados que o frontend precisa: negócio configurado, atendentes, provedor de IA ativo."""
    perfil = negocio.carregar(sessao)
    modelo = MODELOS.get(perfil.modelo, MODELOS[MODELO_PADRAO])
    return {
        "nomeLoja": perfil.nome,
        "segmento": perfil.segmento,
        "emoji": perfil.emoji,
        "modeloNegocio": perfil.modelo,
        "cargoAtendente": perfil.cargo_atendente,
        "provedorIa": obter_ia().nome,
        "modeloIa": cfg.groq_modelo if obter_ia().nome == "groq" else None,
        "modeloSimples": cfg.groq_modelo_simples if obter_ia().nome == "groq" else None,
        "modelosProva": ["simulado", *(cfg.groq_modelos_prova if cfg.groq_api_key else [])],
        "motivosEncerramento": list(MOTIVOS_ENCERRAMENTO),
        "interesses": perfil.rotulos,
        "statusLead": [s.value for s in StatusLead],
        "horarioAtendimento": perfil.descricao_horario,
        "agendamentoOnline": perfil.agendamento_online,
        # Personas do simulador e perguntas prontas da aba Testar, do modelo de origem
        "clientesExemplo": [
            {"nome": c.nome, "telefone": c.telefone, "roteiro": c.roteiro, "sugestoes": list(c.sugestoes)}
            for c in modelo.clientes
        ],
        "exemplosTeste": list(modelo.exemplos_teste),
    }


@rotas.get("/saude")
def saude():
    return {"status": "ok"}


@rotas.websocket("/ws")
async def tempo_real(ws: WebSocket):
    """Canal único de eventos: {tipo: mensagem | conversa | conversa_removida | equipe | config, ...}.

    O painel entra com ?token= do login; o simulador (celular do cliente) com ?telefone= e só recebe
    as mensagens daquele telefone, sem notas internas.
    """
    token, telefone = ws.query_params.get("token"), ws.query_params.get("telefone")
    with SessaoLocal() as sessao:
        relogio = ws.app.dependency_overrides.get(obter_relogio, obter_relogio)()
        logado = atendente_do_token(sessao, token, relogio()) is not None
    if not logado and not telefone:
        await ws.close(code=4401)
        return
    await ws.accept()
    fila = central.inscrever()
    try:
        while True:
            evento = await fila.get()
            if not logado:
                if evento.get("tipo") != "mensagem" or evento.get("telefone") != telefone:
                    continue
                if evento["mensagem"]["autor"] in ("NOTA", "SISTEMA"):
                    continue
            await ws.send_json(evento)
    except (WebSocketDisconnect, asyncio.CancelledError, RuntimeError):
        pass
    finally:
        central.cancelar(fila)
