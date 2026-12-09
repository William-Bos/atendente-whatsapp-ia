from tests.conftest import Cliente


def test_crud_da_base_de_conhecimento_e_ia_usa_pergunta_nova(cliente):
    zap = Cliente(cliente, "5511977770000")
    assert zap.diz("vocês fazem móveis para pet shop?")[0]["tipo"] == "botoes"  # não sabe

    nova = cliente.post("/api/faqs", json={
        "pergunta": "Fazem móveis comerciais?",
        "resposta": "Sim, fazemos móveis para lojas e consultórios.",
        "palavrasChave": ["Comercial", "comerciais", "loja", "pet shop", "comercial"],
    })
    assert nova.status_code == 201
    assert nova.json()["palavrasChave"] == ["comercial", "comerciais", "loja", "pet shop"]

    assert "consultórios" in zap.diz("e para pet shop, fazem?")[0]["texto"]

    faq_id = nova.json()["id"]
    desativada = cliente.put(f"/api/faqs/{faq_id}", json={**nova.json(), "ativo": False})
    assert desativada.json()["ativo"] is False
    assert cliente.delete(f"/api/faqs/{faq_id}").status_code == 204
    assert cliente.delete(f"/api/faqs/{faq_id}").status_code == 404


def test_painel_recebe_eventos_em_tempo_real(cliente):
    token = cliente.headers["Authorization"].removeprefix("Bearer ")
    with cliente.websocket_connect(f"/api/ws?token={token}") as ws:
        Cliente(cliente, "5511966660000", "Rita").diz("oi")
        eventos = [ws.receive_json() for _ in range(3)]

    tipos = [e["tipo"] for e in eventos]
    assert tipos == ["mensagem", "mensagem", "conversa"]
    assert eventos[0]["mensagem"]["autor"] == "CLIENTE"
    assert eventos[1]["mensagem"]["tipo"] == "lista"
    assert eventos[2]["conversa"]["lead"]["nome"] == "Rita"


def test_config_informa_provedor(cliente):
    config = cliente.get("/api/config").json()
    assert config["provedorIa"] == "simulado"
    assert "Agendou consulta" in config["motivosEncerramento"]


def test_tempo_real_sem_login_so_com_telefone(cliente):
    import pytest
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect), cliente.websocket_connect("/api/ws") as ws:
        ws.receive_json()
