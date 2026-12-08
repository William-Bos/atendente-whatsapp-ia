"""Certo/errado, memória de respostas aprovadas, roteamento entre modelos e prova de qualidade."""

from app.dependencias import obter_ia
from app.dominio.modelos_negocio import MODELOS
from app.dominio.negocio import dados_para_ia, perfil_de_dados
from app.ia.base import ContextoIA, ErroProvedorIA, FaqContexto, Intencao, RespostaIA, TrechoContexto
from app.ia.fabrica import ProvedorRoteado
from app.ia.simulado import ProvedorSimulado
from app.main import app
from app.servicos.prova import nota
from tests.conftest import Cliente

IA_MOVEIS = dados_para_ia(perfil_de_dados(MODELOS["moveis"].perfil))
INTERESSES = IA_MOVEIS["interesses"]


class Espiao:
    """Provedor que conta as chamadas e responde com o simulado."""

    nome = "espiao"

    def __init__(self):
        self.chamadas = 0

    def responder(self, contexto):
        self.chamadas += 1
        return ProvedorSimulado().responder(contexto)


def ultima_resposta_da_ia(cliente_zap: Cliente) -> dict:
    return [m for m in cliente_zap.conversa()["mensagens"] if m["autor"] == "BOT"][-1]


def avaliar(cliente, zap: Cliente, avaliacao: str, correcao: str | None = None):
    conversa = zap.conversa()
    mensagem = ultima_resposta_da_ia(zap)
    return cliente.post(f"/api/conversas/{conversa['id']}/mensagens/{mensagem['id']}/avaliar",
                        json={"avaliacao": avaliacao, "atendente": "Ana", "correcao": correcao})


def test_resposta_aprovada_e_reaproveitada_sem_chamar_a_ia(maria, joao, cliente):
    espiao = Espiao()
    app.dependency_overrides[obter_ia] = lambda: espiao

    maria.diz("Qual a garantia?")
    assert espiao.chamadas == 1
    r = avaliar(cliente, maria, "CERTA")
    assert r.status_code == 200 and r.json()["avaliacao"] == "CERTA"

    resposta = joao.diz("qual é a garantia de vocês?")[0]
    assert espiao.chamadas == 1  # não chamou a IA de novo
    assert resposta["origemResposta"] == "memoria"
    assert "5 anos de garantia" in resposta["texto"]
    assert resposta["fontes"] == ["Pergunta frequente: Qual a garantia?"]

    memoria = cliente.get("/api/treinamento/memoria").json()
    assert [(m["pergunta"], m["usos"], m["aprovadaPor"], m["ativa"]) for m in memoria] == [
        ("Qual a garantia?", 1, "Ana", True)
    ]


def test_pergunta_diferente_nao_usa_a_memoria(maria, joao, cliente):
    maria.diz("Qual a garantia?")
    avaliar(cliente, maria, "CERTA")
    assert joao.diz("Qual o prazo de entrega?")[0]["origemResposta"] == "simulado"


def test_resposta_errada_sem_correcao_vira_pendencia(maria, cliente):
    maria.diz("Qual a garantia?")
    avaliar(cliente, maria, "ERRADA")
    pendentes = cliente.get("/api/treinamento/pendentes").json()
    assert pendentes[0]["motivo"] == "RESPOSTA_ERRADA"
    assert "5 anos" in pendentes[0]["respostaErrada"]
    assert cliente.get("/api/treinamento/memoria").json() == []


def test_correcao_vira_memoria_e_passa_a_ser_usada(maria, joao, cliente):
    maria.diz("Qual a garantia?")
    avaliar(cliente, maria, "ERRADA", correcao="São 5 anos de garantia e 1 ano para a pintura em laca.")
    resposta = joao.diz("qual a garantia?")[0]
    assert resposta["texto"] == "São 5 anos de garantia e 1 ano para a pintura em laca."
    assert resposta["origemResposta"] == "memoria"


def test_memoria_vence_quando_a_fonte_muda(maria, joao, cliente):
    maria.diz("Qual a garantia?")
    avaliar(cliente, maria, "CERTA")
    faq = next(f for f in cliente.get("/api/faqs").json() if f["pergunta"] == "Qual a garantia?")
    cliente.put(f"/api/faqs/{faq['id']}", json={**faq, "resposta": "Agora são 10 anos de garantia."})

    memoria = cliente.get("/api/treinamento/memoria").json()[0]
    assert memoria["ativa"] is False
    assert memoria["motivoInativa"].startswith("Pergunta frequente editada")
    assert joao.diz("qual a garantia?")[0]["texto"] == "Agora são 10 anos de garantia."


def test_memoria_marcada_errada_sai_de_circulacao(maria, joao, cliente):
    maria.diz("Qual a garantia?")
    avaliar(cliente, maria, "CERTA")
    joao.diz("qual a garantia?")  # veio da memória
    avaliar(cliente, joao, "ERRADA")
    assert cliente.get("/api/treinamento/memoria").json()[0]["ativa"] is False


def test_so_resposta_da_ia_pode_ser_avaliada(maria, cliente):
    maria.diz("oi")  # resposta é o menu (regra fixa), não da IA
    assert avaliar(cliente, maria, "CERTA").status_code == 409


def test_tela_de_teste_aprova_e_depois_mostra_a_memoria(cliente):
    cliente.post("/api/treinamento/documentos", json={
        "titulo": "Marcenaria", "conteudo": "Nichos\nFazemos nicho em madeira maciça de cumaru com LED."})
    teste = cliente.post("/api/treinamento/testar", json={"pergunta": "Vocês fazem nicho de cumaru?"}).json()
    assert teste["origem"] == "simulado" and teste["documentoIds"]

    r = cliente.post("/api/treinamento/avaliar", json={
        "pergunta": "Vocês fazem nicho de cumaru?", "resposta": teste["resposta"], "avaliacao": "CERTA",
        "fontes": teste["fontes"], "documentoIds": teste["documentoIds"],
    })
    assert r.status_code == 201

    de_novo = cliente.post("/api/treinamento/testar", json={"pergunta": "fazem nicho de cumaru?"}).json()
    assert de_novo["origem"] == "memoria"
    assert de_novo["similaridadeMemoria"] == 1.0

    # documento editado: memória vence
    usado = teste["documentoIds"][0]
    cliente.patch(f"/api/treinamento/documentos/{usado}", json={"conteudo": "Novo texto sem o assunto. " * 3})
    assert cliente.post("/api/treinamento/testar", json={"pergunta": "fazem nicho de cumaru?"}).json()["origem"] != (
        "memoria"
    )


def test_ensinar_pendencia(maria, joao, cliente):
    maria.diz("vocês vendem colchão?")
    pendente = cliente.get("/api/treinamento/pendentes").json()[0]
    r = cliente.post(f"/api/treinamento/pendentes/{pendente['id']}/ensinar",
                     json={"resposta": "Não vendemos colchão, só móveis planejados."})
    assert r.status_code == 201
    assert cliente.get("/api/treinamento/pendentes").json() == []
    assert joao.diz("vendem colchão?")[0]["texto"] == "Não vendemos colchão, só móveis planejados."


# --------------------------------------------------------------- roteamento


class Falso:
    def __init__(self, modelo: str, falhar: bool = False):
        self.modelo = self.nome = modelo
        self.falhar = falhar
        self.chamadas = 0

    def responder(self, contexto):
        self.chamadas += 1
        if self.falhar:
            raise ErroProvedorIA("fora do ar")
        return RespostaIA(Intencao.RESPONDER, f"resposta do {self.modelo}", modelo=self.modelo)


FAQS = [FaqContexto(1, "Prazo?", "30 dias.", ["prazo"])]


def contexto(texto: str, trechos=()) -> ContextoIA:
    return ContextoIA("Loja", texto, FAQS, INTERESSES, trechos=list(trechos))


def test_pergunta_simples_vai_para_o_modelo_pequeno():
    pequeno, grande = Falso("pequeno"), Falso("grande")
    roteado = ProvedorRoteado(pequeno, grande, ProvedorSimulado())
    assert roteado.responder(contexto("qual o prazo?")).modelo == "pequeno"
    assert roteado.ultima_rota.simples is True


def test_pergunta_dificil_vai_para_o_modelo_grande():
    pequeno, grande = Falso("pequeno"), Falso("grande")
    roteado = ProvedorRoteado(pequeno, grande, ProvedorSimulado())
    pergunta = "se eu mudar de apartamento daqui a dois anos dá para desmontar e adaptar a cozinha no novo?"
    assert roteado.responder(contexto(pergunta)).modelo == "grande"


def test_trecho_forte_tambem_conta_como_simples():
    trecho = TrechoContexto(1, "Manual", "Fazemos painel ripado.", 1.0, 2)
    roteado = ProvedorRoteado(Falso("pequeno"), Falso("grande"), ProvedorSimulado())
    assert roteado.responder(contexto("fazem painel ripado?", [trecho])).modelo == "pequeno"


def test_se_um_modelo_cai_o_outro_assume_e_depois_o_simulado():
    roteado = ProvedorRoteado(Falso("pequeno", falhar=True), Falso("grande"), ProvedorSimulado())
    assert roteado.responder(contexto("qual o prazo?")).modelo == "grande"

    tudo_fora = ProvedorRoteado(Falso("pequeno", falhar=True), Falso("grande", falhar=True), ProvedorSimulado())
    resposta = tudo_fora.responder(contexto("qual o prazo?"))
    assert (resposta.origem, resposta.texto) == ("simulado", "30 dias.")
    assert tudo_fora.falhas == 2


# --------------------------------------------------------------- prova


def test_nota_compara_fatos_da_resposta_aprovada():
    esperada = "O prazo é de 30 a 45 dias úteis, já com a montagem."
    assert nota(esperada, "O prazo é de 30 a 45 dias úteis com montagem inclusa.") == 1.0
    assert nota(esperada, "Leva de 30 a 45 dias úteis com montagem.") >= 0.8  # sem "prazo", ainda acerta
    assert nota(esperada, "Entregamos em 15 dias.") < 0.6


def test_prova_monta_placar_por_modelo(maria, cliente):
    from app.config import obter_configuracoes
    from app.db import SessaoLocal
    from app.servicos import prova

    class Repetidor:
        """Responde exatamente o gabarito (modelo perfeito)."""

        nome = "perfeito"

        def __init__(self, gabarito):
            self.gabarito = gabarito

        def responder(self, contexto):
            return RespostaIA(Intencao.RESPONDER, self.gabarito, tokens=120)

    maria.diz("Qual a garantia?")
    avaliar(cliente, maria, "CERTA")
    gabarito = cliente.get("/api/treinamento/memoria").json()[0]["resposta"]

    provedores = [("quebrado", Falso("quebrado", falhar=True)), ("perfeito", Repetidor(gabarito)),
                  ("simulado", ProvedorSimulado())]
    with SessaoLocal() as sessao:
        rodada = prova.rodar(sessao, obter_configuracoes(), provedores, lambda: maria_relogio())
        resultado = rodada.resultado

    placar = [(m["modelo"], m["acertos"], m["total"]) for m in resultado["modelos"]]
    assert placar[-1] == ("quebrado", 0, 1)
    assert ("perfeito", 1, 1) in placar and ("simulado", 1, 1) in placar
    perfeito = next(m for m in resultado["modelos"] if m["modelo"] == "perfeito")
    assert perfeito["tokensMedios"] == 120
    assert resultado["modelos"][-1]["respostas"][0]["erro"] == "fora do ar"

    assert cliente.get("/api/prova/ultima").json()["modelos"][0]["acertos"] == 1


def maria_relogio():
    from tests.conftest import SEGUNDA_14H

    return SEGUNDA_14H


def test_prova_pela_api(maria, cliente):
    assert cliente.post("/api/prova/rodar").status_code == 422  # sem gabarito ainda
    maria.diz("Qual o prazo de entrega?")
    avaliar(cliente, maria, "CERTA")
    r = cliente.post("/api/prova/rodar").json()
    assert [m["modelo"] for m in r["modelos"]] == ["simulado"]  # sem chave da Groq, só o simulado
    assert r["modelos"][0]["taxaAcerto"] == 1.0
