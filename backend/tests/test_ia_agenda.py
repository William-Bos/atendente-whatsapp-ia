"""Orientações da equipe (encaminhar, rascunho, prompt) e agenda de consultas pelo WhatsApp e pelo painel."""

from datetime import datetime

from app.ia.base import ContextoIA
from app.ia.groq import ProvedorGroq
from tests.conftest import Cliente
from tests.test_filas_equipe import DOMINIO, clinica, equipe, paciente  # noqa: F401


def test_orientacao_com_gatilho_manda_direto_para_a_fila(clinica):  # noqa: F811
    zap = Cliente(clinica, "5511900003333", "Rui")
    resposta = zap.diz("Socorro, estou com muita dor no dente")[0]
    assert "time de *Urgência*" in resposta["texto"]
    conversa = zap.conversa()
    assert (conversa["estado"], conversa["fila"]["nome"], conversa["motivoFila"]) == (
        "FILA", "Urgência", "ENCAMINHADA_PELA_IA")
    evento = clinica.get(f"/api/conversas/{conversa['id']}").json()["eventos"][-1]
    assert evento["detalhe"] == "Dor forte vai direto para a Urgência"
    usos = {o["titulo"]: o["usos"] for o in clinica.get("/api/orientacoes").json()}
    assert usos["Dor forte vai direto para a Urgência"] == 1


def test_rascunho_so_vale_no_teste_ate_publicar(clinica):  # noqa: F811
    convenios = clinica.post("/api/filas", json={"nome": "Convênios", "cor": "roxo"}).json()
    r = clinica.post("/api/orientacoes", json={
        "titulo": "Reembolso vai para Convênios", "instrucao": "Pedido de reembolso do plano vai para Convênios.",
        "gatilhos": ["Reembolso", " reembolso "], "filaId": convenios["id"]})
    assert r.status_code == 201 and r.json()["ativa"] is False and r.json()["gatilhos"] == ["reembolso"]

    pergunta = {"pergunta": "Como peço reembolso do plano?"}
    assert clinica.post("/api/treinamento/testar", json=pergunta).json()["intencao"] != "encaminhar"
    teste = clinica.post("/api/treinamento/testar", json={**pergunta, "incluirRascunhos": True}).json()
    assert (teste["intencao"], teste["fila"], teste["orientacao"]) == (
        "encaminhar", "Convênios", "Reembolso vai para Convênios")

    zap = Cliente(clinica, "5511900003334", "Ana")
    zap.diz("Como peço reembolso do plano?")
    assert zap.conversa()["estado"] == "BOT"  # rascunho não vale para paciente

    orientacao = r.json()
    clinica.put(f"/api/orientacoes/{orientacao['id']}", json={
        "titulo": orientacao["titulo"], "instrucao": orientacao["instrucao"], "gatilhos": ["reembolso"],
        "filaId": convenios["id"], "ativa": True})
    zap.diz("e o reembolso?")
    assert zap.conversa()["fila"]["nome"] == "Convênios"


def test_orientacao_com_fila_precisa_de_gatilho_e_so_gestor_edita(clinica, equipe):  # noqa: F811
    fila = clinica.get("/api/filas").json()[0]
    r = clinica.post("/api/orientacoes", json={"titulo": "Sem gatilho", "instrucao": "Encaminhar sempre",
                                               "filaId": fila["id"]})
    assert r.status_code == 422
    assert equipe("fernanda").post("/api/orientacoes", json={"titulo": "X x x", "instrucao": "Y y y y"}) \
        .status_code == 403


def test_orientacoes_publicadas_vao_no_prompt_da_groq():
    contexto = ContextoIA(nome_loja="Clínica", mensagem="quanto custa um implante?", faqs=[], interesses={},
                          agendamento_online=True,
                          orientacoes=["Preço só depois da avaliação: diga que a avaliação é gratuita."])
    sistema = ProvedorGroq("x", "modelo", "http://groq").montar_mensagens(contexto)[0]["content"]
    assert "Orientações da equipe" in sistema
    assert "- Preço só depois da avaliação" in sistema
    assert '"agendar"' in sistema and "despedida|agendar" in sistema


def test_paciente_marca_consulta_pelo_whatsapp(clinica):  # noqa: F811
    zap = paciente(clinica, 1, "Paula Lima", "limpeza")
    botoes = zap.conversa()["mensagens"][-1]["opcoes"]
    assert [b["id"] for b in botoes] == ["agendar", "humano"]

    lista = zap.diz("Quero marcar um horário")[0]
    assert lista["tipo"] == "lista" and "*Limpeza*" in lista["texto"]
    # segunda, 14h em SP: primeiro horário com 2 h de antecedência é 16h
    assert lista["opcoes"][0]["titulo"] == "Seg 07/12 às 16h"
    assert lista["opcoes"][-1]["id"] == "humano"

    confirmacao = zap.toca(lista["opcoes"][0]["id"])[0]
    assert "marcada para *segunda, 07/12, às 16h*" in confirmacao["texto"]
    marcadas = clinica.get("/api/agenda").json()
    assert [(a["servico"], a["criadoPor"], a["lead"]["nome"]) for a in marcadas] == [
        ("Limpeza", "Assistente virtual", "Paula Lima")]

    # outro paciente não vê mais esse horário e não consegue pegar o mesmo
    outro = paciente(clinica, 2, "Rui", "avaliacao")
    lista2 = outro.toca("agendar")[0]
    assert lista2["opcoes"][0]["titulo"] == "Seg 07/12 às 17h"
    resposta = outro.toca(lista["opcoes"][0]["id"])[0]
    assert "não está mais livre" in resposta["texto"] and resposta["tipo"] == "lista"
    assert len(clinica.get("/api/agenda").json()) == 1


def test_equipe_marca_pelo_painel_e_atualiza_status(clinica, equipe):  # noqa: F811
    equipe("fernanda").status("ONLINE")
    zap = paciente(clinica, 1, "Paula", "avaliacao")
    zap.diz("quero falar com uma atendente")
    conversa_id = zap.conversa()["id"]
    livres = equipe("fernanda").get("/api/agenda/livres").json()
    assert len(livres) == 12

    r = equipe("fernanda").post("/api/agenda", json={"conversaId": conversa_id, "inicio": livres[2]["inicio"]})
    assert r.status_code == 201, r.text
    assert r.json()["criadoPor"] == "Fernanda Rocha"
    assert "Agendado! ✅ *Avaliação / check-up*" in zap.conversa()["mensagens"][-1]["texto"]
    repetida = equipe("fernanda").post("/api/agenda", json={"conversaId": conversa_id, "inicio": livres[2]["inicio"]})
    assert repetida.status_code == 409

    fora = datetime(2026, 12, 13, 15, 0).isoformat() + "Z"  # domingo
    assert equipe("fernanda").post("/api/agenda", json={"conversaId": conversa_id, "inicio": fora}).status_code == 409

    marcado = r.json()
    assert clinica.patch(f"/api/agenda/{marcado['id']}", json={"status": "CANCELADO"}).json()["status"] == "CANCELADO"
    # cancelada libera o horário
    assert livres[2]["inicio"] in [h["inicio"] for h in clinica.get("/api/agenda/livres").json()]


def test_moveis_sem_agenda_online_nao_oferece_horarios(maria):
    maria.diz("oi")
    botoes = maria.toca("int_cozinha")[0]["opcoes"]
    assert [b["id"] for b in botoes] == ["humano"]
    assert maria.diz("quero agendar a medição")[0]["tipo"] != "lista"
