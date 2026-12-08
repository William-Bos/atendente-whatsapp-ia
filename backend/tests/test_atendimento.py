"""Fluxos completos pela API, como o simulador de WhatsApp e o painel usam."""

from tests.conftest import Cliente


def estado(cliente: Cliente) -> str:
    return cliente.conversa()["estado"]


def test_oi_abre_menu_de_ambientes_e_cria_lead(maria, cliente):
    respostas = maria.diz("oi")

    assert len(respostas) == 1
    assert respostas[0]["tipo"] == "lista"
    assert "Olá, Maria!" in respostas[0]["texto"]
    ids = [o["id"] for o in respostas[0]["opcoes"]]
    assert "int_cozinha" in ids and "humano" in ids

    leads = cliente.get("/api/leads").json()
    assert [(lead["nome"], lead["telefone"], lead["status"]) for lead in leads] == [
        ("Maria Souza", "5511988880001", "NOVO")
    ]


def test_escolher_ambiente_registra_interesse(maria, cliente):
    maria.diz("oi")
    respostas = maria.toca("int_cozinha")

    assert "Cozinha" in respostas[0]["texto"]
    assert cliente.get("/api/leads").json()[0]["interesse"] == "cozinha"
    # a mensagem do cliente guarda o título do botão, como no WhatsApp
    assert maria.conversa()["mensagens"][2]["texto"] == "Cozinha"


def test_ia_responde_pergunta_frequente(maria):
    respostas = maria.diz("Qual o prazo de entrega?")
    assert "30 a 45 dias úteis" in respostas[0]["texto"]
    assert respostas[0]["origemResposta"] == "simulado"
    assert estado(maria) == "BOT"


def test_ia_guarda_nome_dito_na_conversa(joao, cliente):
    joao.diz("me chamo João Pedro Alves")
    assert cliente.get("/api/leads").json()[0]["nome"] == "João Pedro"


def test_pedir_atendente_coloca_na_fila_com_posicao(maria, joao):
    r1 = maria.diz("quero falar com um atendente")
    r2 = joao.diz("tem algum vendedor aí?")

    assert "*1º* da fila" in r1[0]["texto"]
    assert "*2º* da fila" in r2[0]["texto"]
    conversa = joao.conversa()
    assert (conversa["estado"], conversa["motivoFila"], conversa["posicaoFila"]) == (
        "FILA", "CLIENTE_PEDIU_HUMANO", 2
    )


def test_ia_que_nao_sabe_duas_vezes_passa_para_humano(maria):
    primeira = maria.diz("vocês vendem geladeira usada?")
    assert "não sei responder" in primeira[0]["texto"]
    assert [o["id"] for o in primeira[0]["opcoes"]] == ["humano", "menu"]
    assert estado(maria) == "BOT"

    segunda = maria.diz("e fogão a lenha?")
    assert "consultor" in segunda[0]["texto"]
    conversa = maria.conversa()
    assert (conversa["estado"], conversa["motivoFila"]) == ("FILA", "IA_SEM_RESPOSTA")


def test_resposta_certa_zera_as_tentativas(maria):
    maria.diz("vocês vendem geladeira usada?")
    maria.diz("qual a garantia?")
    maria.diz("e fogão a lenha?")
    assert estado(maria) == "BOT"


def test_na_fila_o_bot_avisa_posicao_no_maximo_a_cada_5_minutos(maria, relogio):
    maria.diz("atendente por favor")
    relogio.avancar(minutes=1)
    assert maria.diz("alô?") == []  # avisou há 1 minuto, não repete

    relogio.avancar(minutes=5)
    aviso = maria.diz("ainda estou aqui")
    assert "1º* da fila" in aviso[0]["texto"]


def test_fora_do_horario_avisa_quando_o_time_responde(maria, relogio):
    relogio.agora = relogio.agora.replace(day=12, hour=18)  # sábado, 15h em São Paulo
    respostas = maria.diz("quero falar com uma pessoa")
    assert "segunda às 9h" in respostas[0]["texto"]
    assert estado(maria) == "FILA"


def test_cliente_pode_sair_da_fila(maria):
    maria.diz("atendente")
    respostas = maria.toca("sair_fila")
    assert "Voltei a te atender" in respostas[0]["texto"]
    conversa = maria.conversa()
    assert (conversa["estado"], conversa["posicaoFila"]) == ("BOT", None)


def test_atendente_assume_responde_e_devolve_para_ia(maria, cliente):
    maria.diz("quero falar com atendente")
    conversa_id = maria.conversa()["id"]

    r = cliente.post(f"/api/conversas/{conversa_id}/assumir", json={"atendente": "Ana"})
    assert r.status_code == 200
    assert (r.json()["estado"], r.json()["atendente"]) == ("HUMANO", "Ana")
    assert r.json()["lead"]["status"] == "EM_ATENDIMENTO"

    # com humano, o bot fica quieto
    assert maria.diz("quero uma cozinha em L de 3 metros") == []

    r = cliente.post(f"/api/conversas/{conversa_id}/mensagens", json={"atendente": "Ana", "texto": "Perfeito!"})
    assert r.status_code == 201

    outra = cliente.post(f"/api/conversas/{conversa_id}/mensagens", json={"atendente": "Bruno", "texto": "Oi"})
    assert outra.status_code == 409
    assert "está com Ana" in outra.json()["detail"]

    assert cliente.post(f"/api/conversas/{conversa_id}/devolver", json={"atendente": "Ana"}).status_code == 200
    assert estado(maria) == "BOT"
    assert "30 a 45 dias" in maria.diz("qual o prazo?")[0]["texto"]

    mensagens = maria.conversa()["mensagens"]
    assert [m["autor"] for m in mensagens].count("ATENDENTE") == 2  # apresentação + "Perfeito!"
    eventos = [(e["de"], e["para"]) for e in maria.conversa()["eventos"]]
    assert eventos == [("BOT", "FILA"), ("FILA", "HUMANO"), ("HUMANO", "BOT")]


def test_dois_atendentes_nao_assumem_a_mesma_conversa(maria, cliente):
    maria.diz("atendente")
    conversa_id = maria.conversa()["id"]
    cliente.post(f"/api/conversas/{conversa_id}/assumir", json={"atendente": "Ana"})
    r = cliente.post(f"/api/conversas/{conversa_id}/assumir", json={"atendente": "Bruno"})
    assert r.status_code == 409


def test_nao_da_para_devolver_conversa_que_ninguem_assumiu(maria, cliente):
    maria.diz("atendente")
    r = cliente.post(f"/api/conversas/{maria.conversa()['id']}/devolver", json={"atendente": "Ana"})
    assert r.status_code == 409


def test_pegar_proxima_respeita_ordem_de_chegada(maria, joao, cliente, relogio):
    joao.diz("quero um vendedor")
    relogio.avancar(minutes=2)
    maria.diz("quero um atendente")

    primeira = cliente.post("/api/conversas/proxima/assumir", json={"atendente": "Ana"}).json()
    segunda = cliente.post("/api/conversas/proxima/assumir", json={"atendente": "Bruno"}).json()
    vazia = cliente.post("/api/conversas/proxima/assumir", json={"atendente": "Carla"})

    assert (primeira["telefone"], primeira["atendente"]) == (joao.telefone, "Ana")
    assert (segunda["telefone"], segunda["atendente"]) == (maria.telefone, "Bruno")
    assert vazia.status_code == 404


def test_lista_do_painel_mostra_fila_primeiro(maria, joao, cliente):
    joao.diz("oi")
    maria.diz("atendente")
    estados = [c["estado"] for c in cliente.get("/api/conversas").json()]
    assert estados == ["FILA", "BOT"]
    assert [c["telefone"] for c in cliente.get("/api/conversas?estado=BOT").json()] == [joao.telefone]


def test_conversa_encerrada_reabre_com_a_ia(maria, cliente):
    maria.diz("atendente")
    conversa_id = maria.conversa()["id"]
    cliente.post(f"/api/conversas/{conversa_id}/assumir", json={"atendente": "Ana"})
    assert cliente.post(f"/api/conversas/{conversa_id}/encerrar", json={"atendente": "Ana"}).json()["estado"] == (
        "ENCERRADA"
    )

    respostas = maria.diz("oi de novo")
    assert respostas[0]["tipo"] == "lista"
    assert maria.conversa()["eventos"][-1]["motivo"] == "CLIENTE_VOLTOU"


def test_validacao_da_mensagem(cliente):
    sem_conteudo = cliente.post("/api/simulador/mensagens", json={"telefone": "5511988880001"})
    telefone_ruim = cliente.post("/api/simulador/mensagens", json={"telefone": "abc", "texto": "oi"})
    assert sem_conteudo.status_code == telefone_ruim.status_code == 422


def test_recomecar_apaga_conversa_e_lead(maria, cliente):
    maria.diz("oi")
    assert cliente.delete(f"/api/simulador/conversas/{maria.telefone}").status_code == 204
    assert maria.conversa() is None
    assert cliente.get("/api/leads").json() == []


def test_nome_curto_dito_na_conversa_nao_apaga_sobrenome_do_perfil(cliente):
    juliana = Cliente(cliente, "5511988880009", "Juliana Prado")
    juliana.diz("me chamo Juliana, quero um closet")
    lead = cliente.get("/api/leads").json()[0]
    assert (lead["nome"], lead["interesse"]) == ("Juliana Prado", "closet")
