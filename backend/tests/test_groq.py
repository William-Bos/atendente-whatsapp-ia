import json

import httpx
import pytest

from app.dominio.modelos_negocio import MODELOS
from app.dominio.negocio import dados_para_ia, perfil_de_dados
from app.ia.base import ContextoIA, ErroProvedorIA, FaqContexto, Intencao, TrocaMensagem
from app.ia.fabrica import ProvedorComReserva
from app.ia.groq import ProvedorGroq
from app.ia.simulado import ProvedorSimulado

IA_MOVEIS = dados_para_ia(perfil_de_dados(MODELOS["moveis"].perfil))
INTERESSES = IA_MOVEIS["interesses"]

CONTEXTO = ContextoIA(
    nome_loja="Aurora Móveis Planejados",
    mensagem="Qual o prazo? Sou a Paula e quero uma cozinha",
    faqs=[FaqContexto(4, "Qual o prazo de entrega?", "30 a 45 dias úteis.", ["prazo"])],
    interesses=INTERESSES,
    historico=[TrocaMensagem("cliente", "oi"), TrocaMensagem("loja", "Olá! Em que posso ajudar?")],
)


def groq_respondendo(conteudo: str | dict, status: int = 200, guardar: list | None = None) -> ProvedorGroq:
    def tratar(requisicao: httpx.Request) -> httpx.Response:
        if guardar is not None:
            guardar.append(requisicao)
        texto = conteudo if isinstance(conteudo, str) else json.dumps(conteudo)
        return httpx.Response(status, json={"choices": [{"message": {"content": texto}}]})

    return ProvedorGroq("chave-teste", "llama-3.3-70b-versatile", "https://groq.teste/v1/chat/completions",
                        cliente=httpx.Client(transport=httpx.MockTransport(tratar)))


def test_monta_requisicao_com_faqs_historico_e_json_mode():
    requisicoes: list[httpx.Request] = []
    groq_respondendo({"intencao": "responder", "resposta": "De 30 a 45 dias úteis.", "faq_id": 4},
                     guardar=requisicoes).responder(CONTEXTO)

    corpo = json.loads(requisicoes[0].content)
    assert requisicoes[0].headers["Authorization"] == "Bearer chave-teste"
    assert corpo["model"] == "llama-3.3-70b-versatile"
    assert corpo["response_format"] == {"type": "json_object"}
    assert "[4] Qual o prazo de entrega?" in corpo["messages"][0]["content"]
    assert [m["role"] for m in corpo["messages"]] == ["system", "user", "assistant", "user"]


def test_interpreta_resposta_estruturada():
    resposta = groq_respondendo({
        "intencao": "responder", "resposta": "De 30 a 45 dias úteis.", "faq_id": 4,
        "interesse": "cozinha", "nome": "Paula",
    }).responder(CONTEXTO)
    assert resposta.intencao == Intencao.RESPONDER
    assert (resposta.faq_id, resposta.interesse, resposta.nome, resposta.origem) == (4, "cozinha", "Paula", "groq")


def test_descarta_dados_inventados_pelo_modelo():
    resposta = groq_respondendo({
        "intencao": "responder", "resposta": "Ok", "faq_id": 999, "interesse": "piscina", "nome": "  ",
    }).responder(CONTEXTO)
    assert (resposta.faq_id, resposta.interesse, resposta.nome) == (None, None, None)


@pytest.mark.parametrize("conteudo,status", [
    ("isso não é json", 200),
    ({"intencao": "vender_mais", "resposta": "?"}, 200),
    ({"intencao": "responder", "resposta": ""}, 200),
    ({"intencao": "responder", "resposta": "oi"}, 500),
])
def test_erros_viram_erro_do_provedor(conteudo, status):
    with pytest.raises(ErroProvedorIA):
        groq_respondendo(conteudo, status).responder(CONTEXTO)


def test_quando_a_groq_falha_o_simulado_responde():
    provedor = ProvedorComReserva(groq_respondendo("fora do ar", 503), ProvedorSimulado())
    resposta = provedor.responder(CONTEXTO)
    assert resposta.origem == "simulado"
    assert resposta.faq_id == 4
    assert provedor.falhas == 1


def test_fontes_vem_dos_trechos_citados():
    from app.ia.base import TrechoContexto

    contexto = ContextoIA(
        nome_loja="Loja", mensagem="painel ripado?", faqs=CONTEXTO.faqs, interesses=INTERESSES,
        trechos=[TrechoContexto(7, "Manual", "Fazemos painel ripado.", 1.0)],
    )
    requisicoes: list[httpx.Request] = []
    resposta = groq_respondendo({"intencao": "responder", "resposta": "Fazemos sim!", "trecho_ids": ["T7", 99]},
                                guardar=requisicoes).responder(contexto)
    assert resposta.fontes == ("Manual",)
    assert "[T7] (Manual)" in json.loads(requisicoes[0].content)["messages"][0]["content"]
