import pytest

from app.dominio.modelos_negocio import MODELOS
from app.dominio.negocio import dados_para_ia, perfil_de_dados
from app.ia.base import ContextoIA, FaqContexto, Intencao
from app.ia.simulado import ProvedorSimulado

IA_MOVEIS = dados_para_ia(perfil_de_dados(MODELOS["moveis"].perfil))
INTERESSES = IA_MOVEIS["interesses"]

FAQS = [
    FaqContexto(1, "Prazo?", "30 a 45 dias úteis.", ["prazo", "demora", "quanto tempo", "entrega"]),
    FaqContexto(2, "Pagamento?", "Pix e cartão em 12x.", ["pagamento", "pix", "cartao", "parcelar"]),
    FaqContexto(3, "Preço?", "A partir de R$ 1.800 o metro.", ["preco", "valor", "quanto custa", "custa"]),
]


def perguntar(texto: str):
    return ProvedorSimulado().responder(ContextoIA(mensagem=texto, faqs=FAQS, **{**IA_MOVEIS, "nome_loja": "Loja"}))


@pytest.mark.parametrize("texto,faq_id", [
    ("Qual o prazo de entrega?", 1),
    ("quanto tempo DEMORA pra ficar pronto", 1),
    ("Vocês parcelam no cartão?", 2),
    ("dá pra pagar no PIX?", 2),
    ("Quanto custa uma cozinha?", 3),
])
def test_responde_pela_base_de_conhecimento(texto, faq_id):
    resposta = perguntar(texto)
    assert resposta.intencao == Intencao.RESPONDER
    assert resposta.faq_id == faq_id


@pytest.mark.parametrize("texto", ["quero falar com um atendente", "tem alguma PESSOA aí?", "chama o vendedor"])
def test_detecta_pedido_de_humano(texto):
    assert perguntar(texto).intencao == Intencao.HUMANO


@pytest.mark.parametrize("texto", ["oi", "Olá!", "bom dia", "Boa noite, tudo bem?"])
def test_saudacao(texto):
    assert perguntar(texto).intencao == Intencao.SAUDACAO


def test_nao_sabe_o_que_nao_esta_na_base():
    assert perguntar("vocês vendem colchão?").intencao == Intencao.NAO_SEI


def test_extrai_nome_e_interesse():
    resposta = perguntar("Meu nome é Carlos Lima, quero orçar um guarda-roupa para o quarto")
    assert resposta.nome == "Carlos Lima"
    assert resposta.interesse == "dormitorio"


def test_interesse_sozinho_vira_resposta_sobre_o_ambiente():
    resposta = perguntar("tenho interesse em closet")
    assert resposta.intencao == Intencao.RESPONDER
    assert resposta.interesse == "closet"


def test_nome_nao_leva_palavra_de_ligacao():
    assert perguntar("me chamo Ana e quero um closet").nome == "Ana"
