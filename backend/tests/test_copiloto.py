"""Copiloto (resumo e sugestão de resposta), sugestões de conteúdo e desempenho da IA."""

import json

import httpx

from app.dependencias import obter_ia
from app.ia.base import ErroProvedorIA, TrocaMensagem
from app.ia.groq import ProvedorGroq
from app.ia.simulado import ProvedorSimulado
from app.main import app
from tests.test_filas_equipe import DOMINIO, clinica, detalhe, equipe, paciente  # noqa: F401

DUVIDA = "Vocês fazem harmonização facial?"


def test_resumo_por_regras_para_quem_vai_assumir(clinica, equipe):  # noqa: F811
    zap = paciente(clinica, 1, "Igor Santana", "avaliacao")
    zap.diz("Quanto custa a avaliação?")
    zap.diz("quero falar com uma atendente")
    conversa = zap.conversa()
    resumo = clinica.post(f"/api/conversas/{conversa['id']}/copiloto/resumo").json()
    assert resumo["origem"] == "regras"
    texto = resumo["texto"]
    assert "Igor Santana procura Avaliação" in texto
    assert "“Quanto custa a avaliação?”" in texto
    assert "quero falar" not in texto  # pedido de atendente não é pergunta
    assert "fila Recepção" in texto

    fernanda = equipe("fernanda")
    fernanda.status("ONLINE")
    fernanda.post(f"/api/conversas/{conversa['id']}/notas", json={"texto": "Tem convênio, conferir carteirinha."})
    texto = clinica.post(f"/api/conversas/{conversa['id']}/copiloto/resumo").json()["texto"]
    assert "Em atendimento com Fernanda Rocha" in texto
    assert "Última nota da equipe: “Tem convênio, conferir carteirinha.”" in texto


class IaQueResume(ProvedorSimulado):
    def __init__(self, falhar: bool = False):
        self.falhar, self.recebido = falhar, None

    def resumir(self, historico: list[TrocaMensagem], nome_loja: str) -> str:
        if self.falhar:
            raise ErroProvedorIA("fora do ar")
        self.recebido = historico
        return "Paciente quer avaliação; falta marcar."


def test_resumo_pela_ia_sem_a_apresentacao_e_cai_nas_regras_se_falhar(clinica, equipe):  # noqa: F811
    zap = paciente(clinica, 2, "Ana", "avaliacao")
    zap.diz("quero falar com uma atendente")
    fernanda = equipe("fernanda")
    fernanda.status("ONLINE")
    conversa_id = zap.conversa()["id"]

    ia = IaQueResume()
    app.dependency_overrides[obter_ia] = lambda: ia
    resumo = clinica.post(f"/api/conversas/{conversa_id}/copiloto/resumo").json()
    assert resumo == {"texto": "Paciente quer avaliação; falta marcar.", "origem": "groq"}
    assert not any("Aqui é Fernanda" in t.texto for t in ia.recebido)  # apresentação automática não entra

    app.dependency_overrides[obter_ia] = lambda: IaQueResume(falhar=True)
    assert clinica.post(f"/api/conversas/{conversa_id}/copiloto/resumo").json()["origem"] == "regras"
    app.dependency_overrides[obter_ia] = ProvedorSimulado


def test_resumo_na_groq_manda_a_conversa_e_pede_texto_curto():
    requisicoes = []

    def tratar(requisicao: httpx.Request) -> httpx.Response:
        requisicoes.append(requisicao)
        return httpx.Response(200, json={"choices": [{"message": {"content": "  Resumo pronto.  "}}]})

    groq = ProvedorGroq("chave", "llama-3.3-70b-versatile", "https://groq.teste",
                        cliente=httpx.Client(transport=httpx.MockTransport(tratar)))
    texto = groq.resumir([TrocaMensagem("cliente", "Tenho dor"), TrocaMensagem("nota", "Urgente")], "Clínica X")
    assert texto == "Resumo pronto."
    corpo = json.loads(requisicoes[0].content)
    assert "response_format" not in corpo
    assert corpo["messages"][1]["content"] == "Paciente: Tenho dor\nNota interna da equipe: Urgente"


def test_sugestao_de_resposta_usa_a_base_e_avisa_quando_nao_sabe(clinica, equipe):  # noqa: F811
    zap = paciente(clinica, 3, "Rui", "avaliacao")
    zap.diz("quero falar com uma atendente")
    conversa_id = zap.conversa()["id"]
    zap.diz("Onde fica a clínica?")
    sugestao = clinica.post(f"/api/conversas/{conversa_id}/copiloto/sugestao").json()
    assert sugestao["pergunta"] == "Onde fica a clínica?"
    assert "Rua" in sugestao["texto"] and sugestao["fontes"]
    assert len(detalhe(clinica, conversa_id)["mensagens"]) == len(zap.conversa()["mensagens"])  # nada foi enviado

    zap.diz(DUVIDA)
    sugestao = clinica.post(f"/api/conversas/{conversa_id}/copiloto/sugestao").json()
    assert sugestao["texto"] is None and "não cobre" in sugestao["aviso"]


def test_resposta_da_equipe_vira_sugestao_de_conteudo(clinica, equipe):  # noqa: F811
    zap = paciente(clinica, 4, "Lia", "estetica")
    zap.diz(DUVIDA)
    zap.diz(DUVIDA)  # 2x sem resposta: vai para a fila
    assert zap.conversa()["estado"] == "FILA"
    pendente = next(p for p in clinica.get("/api/treinamento/pendentes").json() if p["texto"] == DUVIDA)
    assert pendente["sugestao"] is None  # ninguém respondeu ainda

    fernanda = equipe("fernanda")
    fernanda.status("ONLINE")  # recebe pela distribuição e se apresenta (não conta como resposta)
    conversa_id = zap.conversa()["id"]
    fernanda.post(f"/api/conversas/{conversa_id}/mensagens", json={"texto": "Fazemos sim, com a Dra. Helena."})

    pendente = next(p for p in clinica.get("/api/treinamento/pendentes").json() if p["texto"] == DUVIDA)
    assert (pendente["sugestao"], pendente["sugestaoAutor"]) == ("Fazemos sim, com a Dra. Helena.", "Fernanda Rocha")

    desempenho = clinica.get("/api/ia/desempenho").json()
    assert desempenho["comSugestao"] == 1 and desempenho["semResposta"] >= 1


def test_desempenho_da_ia(clinica, equipe):  # noqa: F811
    resolvida = paciente(clinica, 5, "Bia", "avaliacao")
    resolvida.diz("Onde fica a clínica?")
    pediu = paciente(clinica, 6, "Caio", "avaliacao")
    pediu.diz("quero falar com uma atendente")
    urgencia = paciente(clinica, 7, "Davi", "avaliacao")
    urgencia.diz("Estou com muita dor no dente")

    d = clinica.get("/api/ia/desempenho").json()
    assert (d["conversas"], d["resolvidasPelaIa"]) == (3, 1)
    assert d["passaramParaEquipe"] == {"pacientePediu": 1, "iaNaoSoube": 0, "orientacao": 1}
    assert d["respostasIa"] >= 1
    assert any("Onde fica" in c["fonte"] for c in d["conteudosMaisUsados"])
    assert next(o for o in d["orientacoes"] if o["fila"] == "Urgência")["usos"] == 1
    assert len(d["porDia"]) == 7 and d["porDia"][-1] == {"dia": d["porDia"][-1]["dia"], "resolvidas": 1, "comEquipe": 2}
