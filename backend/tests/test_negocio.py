"""Configurações do negócio e modelos prontos: o mesmo sistema servindo nichos diferentes."""

import pytest

from app.dominio.modelos_negocio import MODELOS
from tests.conftest import Cliente, Painel, entrar


def email(codigo: str, usuario: str | None = None) -> str:
    modelo = MODELOS[codigo]
    usuario = usuario or next(m.usuario for m in modelo.equipe if m.papel == "GESTOR")
    return f"{usuario}@{modelo.dominio}"


def aplicar(cliente, codigo: str, exemplos: bool = False) -> dict:
    """Aplica o modelo. A equipe é trocada, então o gestor do modelo novo entra de novo."""
    r = cliente.post(f"/api/negocio/modelos/{codigo}/aplicar", params={"exemplos": exemplos})
    assert r.status_code == 200, r.text
    assert cliente.get("/api/negocio").status_code == 401  # o login antigo era da equipe anterior
    cliente.headers.update(entrar(cliente, email(codigo)))
    return r.json()


def test_padrao_e_o_modelo_de_moveis(cliente):
    dados = cliente.get("/api/negocio").json()
    assert dados["modelo"] == "moveis"
    assert dados["nome"] == "Aurora Móveis Planejados"
    assert dados["descricaoHorario"] == "segunda a sexta, das 9h às 18h, e sábado, das 9h às 13h"
    modelos = cliente.get("/api/negocio/modelos").json()
    assert [m["codigo"] for m in modelos] == ["moveis", "clinica", "imobiliaria"]
    assert [m["atual"] for m in modelos] == [True, False, False]


def test_clinica_troca_menu_base_de_conhecimento_e_apresentacao_do_atendente(cliente):
    dados = aplicar(cliente, "clinica")
    assert dados["nome"] == "Sorriso Pleno Odontologia"
    assert dados["descricaoHorario"] == "segunda a sexta, das 8h às 19h, e sábado, das 8h às 12h"

    paciente = Cliente(cliente, "5511988880101", "Paula")
    menu = paciente.diz("oi")[0]
    assert "Sorriso Pleno Odontologia" in menu["texto"] and "🦷" in menu["texto"]
    assert "Qual atendimento você procura?" in menu["texto"]
    assert [o["id"] for o in menu["opcoes"]][:3] == ["int_avaliacao", "int_limpeza", "int_clareamento"]

    escolha = paciente.toca("int_ortodontia")[0]
    assert "*Aparelho / ortodontia*" in escolha["texto"]

    convenio = paciente.diz("Vocês atendem convênio?")[0]
    assert "OdontoBem" in convenio["texto"]
    documento = paciente.diz("Quanto tempo dura o tratamento com aparelho?")[0]
    assert "18 a 30 meses" in documento["texto"]
    assert documento["fontes"] == ["Guia de tratamentos e cuidados"]

    # a base antiga (móveis) não existe mais
    assert paciente.diz("Vocês fazem painel ripado?")[0]["texto"].startswith("Hmm")

    paciente.diz("quero falar com a recepção")
    conversa = paciente.conversa()
    assert conversa["estado"] == "FILA"
    assert conversa["fila"]["nome"] == "Orçamentos"  # aparelho é com o time de orçamentos
    fernanda = Painel(cliente, email("clinica", "fernanda"))
    r = fernanda.post(f"/api/conversas/{conversa['id']}/assumir")
    assert r.status_code == 409 and "fila que não é sua" in r.json()["detail"]
    r = Painel(cliente, email("clinica", "lucas")).post(f"/api/conversas/{conversa['id']}/assumir")
    assert r.status_code == 200
    ultima = paciente.conversa()["mensagens"][-1]["texto"]
    assert "Aqui é Lucas, da recepção da Sorriso Pleno Odontologia" in ultima


def test_imobiliaria_identifica_interesse_pelo_texto(cliente):
    aplicar(cliente, "imobiliaria")
    joana = Cliente(cliente, "5511988880102", "Joana")
    resposta = joana.diz("Quero alugar um apartamento, preciso de fiador?")[0]
    assert "seguro-fiança" in resposta["texto"]
    lead = cliente.get("/api/leads").json()[0]
    assert lead["interesse"] == "alugar"

    metricas = cliente.get("/api/metricas").json()
    assert metricas["leadsPorInteresse"][0]["rotulo"] == "Alugar imóvel"
    config = cliente.get("/api/config").json()
    assert config["nomeLoja"] == "Morada Nova Imóveis"
    assert [a["nome"] for a in cliente.get("/api/equipe").json()] == ["Marta Souza", "Roberto", "Sílvia", "Tiago"]
    assert config["clientesExemplo"][1]["roteiro"] == "Pede um corretor"


def test_aplicar_modelo_apaga_dados_do_negocio_anterior(cliente, maria):
    maria.diz("oi")
    maria.diz("vocês vendem colchão?")
    assert cliente.get("/api/leads").json()
    aplicar(cliente, "clinica")
    assert cliente.get("/api/leads").json() == []
    assert cliente.get("/api/treinamento/pendentes").json() == []
    assert [d["titulo"] for d in cliente.get("/api/treinamento/documentos").json()] == [
        "Guia de tratamentos e cuidados"
    ]


def test_aplicar_com_exemplos_gera_conversas_do_nicho(cliente):
    aplicar(cliente, "imobiliaria", exemplos=True)
    metricas = cliente.get("/api/metricas").json()
    assert metricas["totalLeads"] == 30  # 22 da semana + 8 de agora
    rotulos = {i["rotulo"] for i in metricas["leadsPorInteresse"]}
    assert rotulos <= {"Comprar apartamento", "Comprar casa", "Alugar imóvel", "Vender meu imóvel",
                       "Lançamentos na planta", "Imóvel comercial", "Não informado"}
    assert len(cliente.get("/api/treinamento/memoria").json()) >= 3  # aprovadas no início + 👍 da equipe
    assert cliente.get("/api/treinamento/pendentes").json()  # perguntas que a base não cobre


@pytest.mark.parametrize("codigo", list(MODELOS))
def test_roteiros_do_simulador_funcionam_em_cada_modelo(cliente, codigo):
    """As frases prontas de cada persona fazem o que o roteiro promete."""
    aplicar(cliente, codigo)
    resolve, pede_humano, documento, *_ = MODELOS[codigo].clientes

    zap = Cliente(cliente, resolve.telefone, resolve.nome)
    for frase in resolve.sugestoes:
        zap.diz(frase)
    conversa = zap.conversa()
    assert conversa["estado"] == "BOT"
    origens = [m["origemResposta"] for m in conversa["mensagens"] if m["autor"] == "BOT"]
    assert "faq" in origens or "simulado" in origens

    zap = Cliente(cliente, pede_humano.telefone, pede_humano.nome)
    for frase in pede_humano.sugestoes[:2]:
        zap.diz(frase)
    assert zap.conversa()["motivoFila"] == "CLIENTE_PEDIU_HUMANO"

    zap = Cliente(cliente, documento.telefone, documento.nome)
    zap.diz(documento.sugestoes[0])
    resposta = zap.diz(documento.sugestoes[1])[0]
    assert resposta["fontes"] == [MODELOS[codigo].documento_titulo], resposta
    zap.diz(documento.sugestoes[2])
    zap.diz(documento.sugestoes[3])
    assert zap.conversa()["motivoFila"] == "IA_SEM_RESPOSTA"


@pytest.mark.parametrize("codigo", list(MODELOS))
def test_exemplos_da_aba_testar(cliente, codigo):
    """Os três primeiros exemplos têm resposta na base; o último não (vira pendência)."""
    aplicar(cliente, codigo)
    *conhecidos, desconhecido = MODELOS[codigo].exemplos_teste
    for pergunta in conhecidos:
        r = cliente.post("/api/treinamento/testar", json={"pergunta": pergunta}).json()
        assert r["intencao"] == "responder", (pergunta, r)
    r = cliente.post("/api/treinamento/testar", json={"pergunta": desconhecido}).json()
    assert r["intencao"] == "nao_sei", (desconhecido, r)


def perfil_editado(cliente, **mudancas) -> dict:
    dados = cliente.get("/api/negocio").json()
    dados.update(mudancas)
    return dados


def test_editar_configuracoes(cliente, relogio, maria):
    dados = perfil_editado(
        cliente, nome="Ateliê Ponto Firme", emoji="🧵", pergunta_menu="O que você quer costurar?",
        expediente={"0": ["10:00", "16:30"]},
        interesses=[{"rotulo": "Ajuste de roupa", "palavras": ["ajuste", "barra"]}, {"rotulo": "Vestido de festa"}],
    )
    dados["perguntaMenu"] = dados.pop("pergunta_menu")
    r = cliente.put("/api/negocio", json=dados)
    assert r.status_code == 200, r.text
    salvo = r.json()
    assert salvo["editado"] is True and salvo["modelo"] == "moveis"
    assert salvo["descricaoHorario"] == "segunda, das 10h às 16h30"
    assert [i["codigo"] for i in salvo["interesses"]] == ["ajuste_de_roupa", "vestido_de_festa"]
    assert salvo["interesses"][1]["palavras"] == ["vestido de festa"]

    menu = maria.diz("oi")[0]
    assert "Ateliê Ponto Firme" in menu["texto"] and "O que você quer costurar?" in menu["texto"]
    assert [o["id"] for o in menu["opcoes"]] == ["int_ajuste_de_roupa", "int_vestido_de_festa", "humano"]
    maria.diz("preciso fazer a barra da calça")
    assert cliente.get("/api/leads").json()[0]["interesse"] == "ajuste_de_roupa"

    relogio.avancar(hours=1)  # segunda 15h: ainda aberto até 16h30
    fila = maria.diz("quero falar com uma pessoa")[0]["texto"]
    assert "1º* da fila" in fila


def test_fora_do_horario_configurado_avisa_quando_abre(cliente, relogio, maria):
    dados = perfil_editado(cliente, expediente={"2": ["08:00", "12:00"]})
    assert cliente.put("/api/negocio", json=dados).status_code == 200
    texto = maria.diz("quero falar com um atendente")[0]["texto"]
    assert "Nosso time atende quarta, das 8h às 12h" in texto
    assert "quarta às 8h" in texto


@pytest.mark.parametrize("mudanca,erro", [
    ({"respostaInteresse": "Anotado!"}, "{interesse}"),
    ({"interesses": []}, "pelo menos uma opção"),
    ({"interesses": [{"rotulo": f"Opção {i}"} for i in range(10)]}, "no máximo 9"),
    ({"expediente": {"0": ["18:00", "09:00"]}}, "antes do fechamento"),
    ({"expediente": {"0": ["9h", "18h"]}}, "HH:MM"),
])
def test_configuracao_invalida(cliente, mudanca, erro):
    dados = cliente.get("/api/negocio").json()
    dados.update(mudanca)
    r = cliente.put("/api/negocio", json=dados)
    assert r.status_code == 422
    assert erro in r.json()["detail"]


def test_modelo_inexistente(cliente):
    assert cliente.post("/api/negocio/modelos/padaria/aplicar").status_code == 404


def test_personas_da_clinica_marcam_avaliacao_e_vao_para_urgencia(cliente):
    aplicar(cliente, "clinica")
    *_, marca, urgencia = MODELOS["clinica"].clientes
    zap = Cliente(cliente, marca.telefone, marca.nome)
    for frase in marca.sugestoes:
        resposta = zap.diz(frase)
    horarios = [o["id"] for o in resposta[-1]["opcoes"] if o["id"].startswith("agenda_")]
    assert horarios
    zap.toca(horarios[0])
    assert "ficou marcada" in zap.conversa()["mensagens"][-1]["texto"]

    zap = Cliente(cliente, urgencia.telefone, urgencia.nome)
    zap.diz(urgencia.sugestoes[0])
    assert (zap.conversa()["fila"]["nome"], zap.conversa()["motivoFila"]) == ("Urgência", "ENCAMINHADA_PELA_IA")
