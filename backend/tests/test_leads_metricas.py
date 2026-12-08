from tests.conftest import Cliente


def test_atualizar_status_do_lead(maria, cliente):
    maria.diz("oi")
    lead_id = cliente.get("/api/leads").json()[0]["id"]

    r = cliente.patch(f"/api/leads/{lead_id}", json={"status": "CONVERTIDO", "observacao": "Fechou a cozinha"})
    assert r.status_code == 200
    assert r.json()["status"] == "CONVERTIDO"
    assert cliente.get("/api/leads?status=CONVERTIDO").json()[0]["observacao"] == "Fechou a cozinha"

    assert cliente.patch(f"/api/leads/{lead_id}", json={"status": "SUMIU"}).status_code == 422
    assert cliente.patch(f"/api/leads/{lead_id}", json={"interesse": "piscina"}).status_code == 422
    assert cliente.patch("/api/leads/999", json={"status": "PERDIDO"}).status_code == 404


def test_metricas(cliente, relogio):
    ana, bia, caio = (Cliente(cliente, f"551199990000{i}", n) for i, n in enumerate(["Ana", "Bia", "Caio"]))

    ana.diz("qual o prazo de entrega?")  # resolvida só pela IA
    ana.toca("int_cozinha")

    bia.diz("atendente")  # pediu humano, esperou 4 minutos
    relogio.avancar(minutes=4)
    cliente.post(f"/api/conversas/{bia.conversa()['id']}/assumir", json={"atendente": "Ana"})

    caio.diz("vende geladeira?")  # IA não soube 2x
    caio.diz("e fogão?")
    relogio.avancar(minutes=2)
    cliente.post(f"/api/conversas/{caio.conversa()['id']}/assumir", json={"atendente": "Bruno"})

    lead_ana = next(lead for lead in cliente.get("/api/leads").json() if lead["nome"] == "Ana")
    cliente.patch(f"/api/leads/{lead_ana['id']}", json={"status": "CONVERTIDO"})

    m = cliente.get("/api/metricas").json()
    assert m["totalLeads"] == 3
    assert m["leadsPorStatus"] == {"NOVO": 0, "EM_ATENDIMENTO": 2, "CONVERTIDO": 1, "PERDIDO": 0}
    assert m["taxaConversao"] == round(1 / 3, 4)
    assert m["totalConversas"] == 3
    assert m["resolvidasPelaIa"] == 1
    assert m["transferenciasPorMotivo"] == {"CLIENTE_PEDIU_HUMANO": 1, "IA_SEM_RESPOSTA": 1}
    assert m["tempoMedioEsperaSegundos"] == 3 * 60  # (4 min + 2 min) / 2
    assert m["emAtendimentoAgora"] == 2
    assert m["naFilaAgora"] == 0
    assert {"interesse": "cozinha", "rotulo": "Cozinha", "leads": 1} in m["leadsPorInteresse"]
    assert len(m["leadsPorDia"]) == 7
