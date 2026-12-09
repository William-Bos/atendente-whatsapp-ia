"""Login, filas por setor, distribuição automática, transferências, etiquetas e permissões (modelo da clínica)."""

import pytest

from tests.conftest import Cliente, Painel, entrar

DOMINIO = "sorrisopleno.com.br"


@pytest.fixture
def clinica(cliente):
    r = cliente.post("/api/negocio/modelos/clinica/aplicar", params={"exemplos": False})
    assert r.status_code == 200
    cliente.headers.update(entrar(cliente, f"helena@{DOMINIO}"))
    return cliente


@pytest.fixture
def equipe(clinica):
    abertos: dict[str, Painel] = {}

    def abrir(usuario: str) -> Painel:
        if usuario not in abertos:
            abertos[usuario] = Painel(clinica, f"{usuario}@{DOMINIO}")
        return abertos[usuario]

    return abrir


def paciente(http, n: int, nome: str, interesse: str) -> Cliente:
    zap = Cliente(http, f"551190000{n:04d}", nome)
    zap.diz("oi")
    zap.toca(f"int_{interesse}")
    return zap


def pede_humano(zap: Cliente) -> dict:
    zap.diz("quero falar com uma atendente")
    return zap.conversa()


def detalhe(http, conversa_id: int) -> dict:
    return http.get(f"/api/conversas/{conversa_id}").json()


# ------------------------------------------------------------------ login

def test_login(clinica):
    assert clinica.post("/api/auth/entrar", json={"email": f"fernanda@{DOMINIO}", "senha": "errada"}).status_code == 401
    assert clinica.get("/api/conversas", headers={"Authorization": "Bearer inventado"}).status_code == 401
    fernanda = Painel(clinica, f"FERNANDA@{DOMINIO}")
    assert (fernanda.eu["nome"], fernanda.eu["papel"]) == ("Fernanda Rocha", "ATENDENTE")
    assert [f["nome"] for f in fernanda.eu["filas"]] == ["Recepção", "Urgência"]

    fernanda.status("ONLINE")
    assert fernanda.post("/api/auth/sair").status_code == 204
    assert fernanda.get("/api/auth/eu").status_code == 401
    pessoa = next(a for a in clinica.get("/api/equipe").json() if a["nome"] == "Fernanda Rocha")
    assert pessoa["status"] == "OFFLINE"  # saiu: não recebe mais conversas


def test_simulador_e_config_nao_exigem_login(clinica):
    clinica.headers.pop("Authorization")
    assert clinica.get("/api/config").status_code == 200
    assert Cliente(clinica, "5511900001111", "Ana").diz("oi")
    assert clinica.get("/api/leads").status_code == 401


# ------------------------------------------------------------------ filas e distribuição

def test_interesse_escolhe_a_fila_e_quem_esta_online_recebe(clinica, equipe):
    equipe("fernanda").status("ONLINE")

    conversa = pede_humano(paciente(clinica, 1, "Paula Lima", "limpeza"))
    assert conversa["estado"] == "HUMANO"
    assert (conversa["fila"]["nome"], conversa["atendente"]["nome"]) == ("Recepção", "Fernanda Rocha")
    assert "Aqui é Fernanda" in conversa["mensagens"][-1]["texto"]
    assert detalhe(clinica, conversa["id"])["eventos"][-1]["motivo"] == "DISTRIBUIDA"

    # implante é do time de orçamentos: Lucas está offline, então espera
    zap = paciente(clinica, 2, "Rui Alves", "implante")
    conversa = pede_humano(zap)
    assert (conversa["estado"], conversa["fila"]["nome"], conversa["posicaoFila"]) == ("FILA", "Orçamentos", 1)
    assert "*1º* da fila" in conversa["mensagens"][-1]["texto"]

    equipe("lucas").status("ONLINE")  # ficou online: a fila anda sozinha
    conversa = zap.conversa()
    assert (conversa["estado"], conversa["atendente"]["nome"]) == ("HUMANO", "Lucas Moreira")


def test_pausa_nao_recebe_e_distribuicao_equilibra(clinica, equipe):
    equipe("fernanda").status("ONLINE")
    equipe("priscila").status("PAUSA")
    a = pede_humano(paciente(clinica, 1, "Ana", "limpeza"))
    b = pede_humano(paciente(clinica, 2, "Bia", "avaliacao"))
    assert {a["atendente"]["nome"], b["atendente"]["nome"]} == {"Fernanda Rocha"}

    equipe("priscila").status("ONLINE")
    c = pede_humano(paciente(clinica, 3, "Caio", "clareamento"))
    assert c["atendente"]["nome"] == "Priscila Andrade"  # tem menos conversas


def test_limite_de_conversas_e_fila_andando_quando_libera(clinica, equipe):
    helena = Painel(clinica, f"helena@{DOMINIO}")
    fernanda = equipe("fernanda")
    dados = {"nome": "Fernanda Rocha", "email": f"fernanda@{DOMINIO}", "papel": "ATENDENTE",
             "limiteConversas": 1, "filas": [f["id"] for f in fernanda.eu["filas"]]}
    assert helena.put(f"/api/equipe/{fernanda.eu['id']}", json=dados).status_code == 200
    fernanda.status("ONLINE")

    primeira = pede_humano(paciente(clinica, 1, "Ana", "limpeza"))
    zap = paciente(clinica, 2, "Bia", "limpeza")
    assert pede_humano(zap)["estado"] == "FILA"
    assert fernanda.get("/api/conversas/contagem").json()["fila"] == 1

    r = fernanda.post(f"/api/conversas/{primeira['id']}/encerrar", json={"motivo": "Agendou consulta"})
    assert r.status_code == 200
    assert zap.conversa()["atendente"]["nome"] == "Fernanda Rocha"


def test_pegar_proxima_so_das_minhas_filas(clinica, equipe):
    pede_humano(paciente(clinica, 1, "Ana", "implante"))  # Orçamentos
    r = equipe("priscila").post("/api/conversas/proxima/assumir")  # Recepção e Pós-tratamento
    assert r.status_code == 404
    assert equipe("lucas").post("/api/conversas/proxima/assumir").json()["atendente"]["nome"] == "Lucas Moreira"


# ------------------------------------------------------------------ transferências

def test_transferir_para_outra_fila_com_nota(clinica, equipe):
    equipe("fernanda").status("ONLINE")
    zap = paciente(clinica, 1, "Paula", "avaliacao")
    conversa = pede_humano(zap)
    orcamentos = next(f for f in clinica.get("/api/filas").json() if f["nome"] == "Orçamentos")

    r = equipe("fernanda").post(f"/api/conversas/{conversa['id']}/transferir",
                                json={"filaId": orcamentos["id"], "nota": "Quer parcelar o implante"})
    assert r.status_code == 200, r.text
    assert (r.json()["estado"], r.json()["fila"]["nome"], r.json()["atendente"]) == ("FILA", "Orçamentos", None)
    assert "time de *Orçamentos*" in zap.conversa()["mensagens"][-1]["texto"]

    painel = detalhe(clinica, conversa["id"])
    nota = [m for m in painel["mensagens"] if m["autor"] == "NOTA"]
    assert [(n["texto"], n["nomeAutor"]) for n in nota] == [("Quer parcelar o implante", "Fernanda Rocha")]
    ultimo = painel["eventos"][-1]
    assert (ultimo["motivo"], ultimo["fila"], ultimo["detalhe"], ultimo["atendente"]) == (
        "TRANSFERIDA_FILA", "Orçamentos", "Quer parcelar o implante", "Fernanda Rocha")
    # o paciente nunca vê a nota
    assert all(m["autor"] != "NOTA" for m in zap.conversa()["mensagens"])

    assert equipe("fernanda").post(f"/api/conversas/{conversa['id']}/mensagens", json={"texto": "oi"}).status_code \
        == 409
    equipe("lucas").status("ONLINE")
    assert zap.conversa()["atendente"]["nome"] == "Lucas Moreira"


def test_transferir_direto_para_uma_pessoa(clinica, equipe):
    equipe("fernanda").status("ONLINE")
    zap = paciente(clinica, 1, "Paula", "avaliacao")
    conversa = pede_humano(zap)
    priscila = equipe("priscila")

    r = equipe("fernanda").post(f"/api/conversas/{conversa['id']}/transferir",
                                json={"atendenteId": priscila.eu["id"], "nota": "Paciente do pós-operatório"})
    assert r.json()["atendente"]["nome"] == "Priscila Andrade"
    assert "Aqui é Priscila" in zap.conversa()["mensagens"][-1]["texto"]
    evento = detalhe(clinica, conversa["id"])["eventos"][-1]
    assert (evento["motivo"], evento["atendente"], evento["paraAtendente"]) == (
        "TRANSFERIDA_ATENDENTE", "Fernanda Rocha", "Priscila Andrade")
    assert priscila.post(f"/api/conversas/{conversa['id']}/mensagens", json={"texto": "Oi!"}).status_code == 201


def test_quem_pode_transferir(clinica, equipe):
    equipe("fernanda").status("ONLINE")
    conversa = pede_humano(paciente(clinica, 1, "Paula", "avaliacao"))
    lucas = equipe("lucas")
    r = equipe("priscila").post(f"/api/conversas/{conversa['id']}/transferir", json={"atendenteId": lucas.eu["id"]})
    assert r.status_code == 409 and "está com Fernanda Rocha" in r.json()["detail"]
    # a gestora pode redistribuir qualquer conversa
    r = clinica.post(f"/api/conversas/{conversa['id']}/transferir", json={"atendenteId": lucas.eu["id"]})
    assert r.json()["atendente"]["nome"] == "Lucas Moreira"
    assert clinica.post(f"/api/conversas/{conversa['id']}/transferir", json={}).status_code == 422


# ------------------------------------------------------------------ etiquetas, caixas e notas

def test_etiquetas_e_filtros(clinica, equipe):
    equipe("fernanda").status("ONLINE")
    a = pede_humano(paciente(clinica, 1, "Ana", "avaliacao"))
    paciente(clinica, 2, "Bia", "limpeza")
    etiquetas = {e["nome"]: e["id"] for e in clinica.get("/api/etiquetas").json()}

    r = equipe("fernanda").put(f"/api/conversas/{a['id']}/etiquetas",
                               json={"etiquetaIds": [etiquetas["Convênio"], etiquetas["Primeira consulta"]]})
    assert [e["nome"] for e in r.json()["etiquetas"]] == ["Convênio", "Primeira consulta"]

    com_convenio = clinica.get("/api/conversas", params={"etiqueta_id": etiquetas["Convênio"]}).json()
    assert [c["lead"]["nome"] for c in com_convenio] == ["Ana"]
    assert [c["lead"]["nome"] for c in clinica.get("/api/conversas", params={"busca": "bi"}).json()] == ["Bia"]
    assert equipe("fernanda").get("/api/conversas/contagem").json() == {"minhas": 1, "fila": 0, "ia": 1, "todas": 2}
    assert clinica.get("/api/etiquetas/uso").json() == {str(etiquetas["Convênio"]): 1,
                                                       str(etiquetas["Primeira consulta"]): 1}


def test_nota_interna_em_conversa_com_a_ia(clinica, equipe):
    zap = paciente(clinica, 1, "Ana", "avaliacao")
    conversa_id = zap.conversa()["id"]
    r = equipe("priscila").post(f"/api/conversas/{conversa_id}/notas", json={"texto": "Ligou ontem também"})
    assert r.status_code == 201 and r.json()["autor"] == "NOTA"
    assert all(m["autor"] != "NOTA" for m in zap.conversa()["mensagens"])


# ------------------------------------------------------------------ gestão

def test_so_gestor_configura(clinica, equipe):
    fernanda = equipe("fernanda")
    assert fernanda.post("/api/filas", json={"nome": "Convênios"}).status_code == 403
    assert fernanda.post("/api/etiquetas", json={"nome": "VIP"}).status_code == 403
    assert fernanda.get("/api/filas").status_code == 200

    r = clinica.post("/api/filas", json={"nome": "Convênios", "cor": "roxo", "interesses": ["limpeza"]})
    assert r.status_code == 201
    filas = {f["nome"]: f for f in clinica.get("/api/filas").json()}
    assert "limpeza" not in filas["Recepção"]["interesses"]  # interesse só tem uma fila dona

    recepcao = filas["Recepção"]
    assert clinica.delete(f"/api/filas/{recepcao['id']}").status_code == 422  # é a padrão

    r = clinica.post("/api/equipe", json={"nome": "Júlia", "email": f"julia@{DOMINIO}", "filas": [recepcao["id"]],
                                          "senha": "segura123"})
    assert r.status_code == 201
    assert clinica.post("/api/auth/entrar", json={"email": f"julia@{DOMINIO}", "senha": "segura123"}).status_code == 200
    assert clinica.post("/api/equipe", json={"nome": "X", "email": f"julia@{DOMINIO}"}).status_code == 422


def test_nao_fica_sem_gestor(clinica):
    helena = next(a for a in clinica.get("/api/equipe").json() if a["papel"] == "GESTOR")
    r = clinica.put(f"/api/equipe/{helena['id']}", json={"nome": helena["nome"], "email": helena["email"],
                                                         "papel": "ATENDENTE"})
    assert r.status_code == 422 and "pelo menos um gestor" in r.json()["detail"]


def test_exemplos_da_clinica_mostram_movimento_de_agora(clinica):
    r = clinica.post("/api/negocio/modelos/clinica/aplicar", params={"exemplos": True})
    assert r.status_code == 200
    clinica.headers.update(entrar(clinica, f"helena@{DOMINIO}"))
    filas = {f["nome"]: f for f in clinica.get("/api/filas").json()}
    assert filas["Recepção"]["aguardando"] >= 1
    equipe = {a["nome"]: a for a in clinica.get("/api/equipe").json()}
    assert equipe["Fernanda Rocha"]["carga"] == 3 and equipe["Fernanda Rocha"]["status"] == "ONLINE"
    assert equipe["Priscila Andrade"]["status"] == "PAUSA"
    assert any(c["etiquetas"] for c in clinica.get("/api/conversas?caixa=encerradas").json())
