from app.servicos.conhecimento import dividir_em_trechos, termos_relevantes
from tests.conftest import Cliente

POLITICA = """Política de troca
Móveis planejados não têm troca por arrependimento, porque são feitos sob medida.

Visita de assistência
A visita de assistência técnica dentro da garantia é gratuita e agendada em até 5 dias úteis.

Pets
Recomendamos acabamento em laca ou BP texturizado para quem tem gato, pois resiste melhor a arranhões."""


def pdf_com_texto(texto: str) -> bytes:
    """PDF mínimo de uma página com texto (sem depender de biblioteca para gerar)."""
    stream = f"BT /F1 12 Tf 40 760 Td ({texto}) Tj ET".encode("latin-1")
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    saida = b"%PDF-1.4\n"
    posicoes = []
    for i, obj in enumerate(objetos, start=1):
        posicoes.append(len(saida))
        saida += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(saida)
    saida += f"xref\n0 {len(objetos) + 1}\n0000000000 65535 f \n".encode()
    saida += b"".join(f"{p:010d} 00000 n \n".encode() for p in posicoes)
    saida += f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return saida


def test_divide_por_assunto_e_junta_titulo_solto():
    trechos = dividir_em_trechos("Título\n\nParágrafo um. " + "a" * 100 + "\n\nParágrafo dois.")
    assert trechos == ["Título\n\nParágrafo um. " + "a" * 100, "Parágrafo dois."]


def test_paragrafo_grande_e_quebrado_por_frases():
    frase = "Esta é uma frase de exemplo com várias palavras. "
    trechos = dividir_em_trechos(frase * 40, tamanho=200)
    assert len(trechos) > 1
    assert all(len(t) <= 200 for t in trechos)
    assert all(t.endswith(".") for t in trechos)


def test_termos_relevantes_ignoram_palavras_vazias():
    assert termos_relevantes("Vocês fazem PAINEL ripado para a sala?") == ["painel", "ripado", "sala"]


def test_cliente_recebe_resposta_do_manual_com_fonte(maria):
    respostas = maria.diz("Vocês fazem painel ripado?")
    assert "painel ripado em MDF" in respostas[0]["texto"]
    assert respostas[0]["fontes"] == ["Manual de produtos e serviços"]


def test_documento_novo_ensina_a_ia_na_hora(cliente):
    zap = Cliente(cliente, "5511955550000")
    antes = zap.diz("tenho gato, qual acabamento resiste a arranhões?")[0]
    assert "texturizado" not in antes["texto"]  # ainda não sabe sobre pets

    r = cliente.post("/api/treinamento/documentos", json={"titulo": "Política e dicas", "conteudo": POLITICA})
    assert r.status_code == 201
    documento = r.json()
    assert documento["totalTrechos"] == 3

    resposta = zap.diz("tenho gato, qual acabamento resiste a arranhões?")[0]
    assert "laca ou BP texturizado" in resposta["texto"]
    assert resposta["fontes"] == ["Política e dicas"]

    # desativado, sai da busca
    cliente.patch(f"/api/treinamento/documentos/{documento['id']}", json={"ativo": False})
    teste = cliente.post("/api/treinamento/testar", json={"pergunta": "acabamento para gato"}).json()
    assert "Política e dicas" not in [t["documento"] for t in teste["trechos"]]


def test_editar_conteudo_reindexa(cliente):
    doc = cliente.post("/api/treinamento/documentos", json={"titulo": "Avisos", "conteudo": "Fechamos no feriado."
                                                            " de Carnaval o dia todo."}).json()
    editado = cliente.patch(f"/api/treinamento/documentos/{doc['id']}",
                            json={"conteudo": "Abrimos no Natal das 9h às 12h para retirada de pedidos."}).json()
    assert "Natal" in editado["trechos"][0]["texto"]
    teste = cliente.post("/api/treinamento/testar", json={"pergunta": "abre no natal?"}).json()
    assert teste["trechos"][0]["documento"] == "Avisos"
    assert cliente.delete(f"/api/treinamento/documentos/{doc['id']}").status_code == 204
    assert cliente.get(f"/api/treinamento/documentos/{doc['id']}").status_code == 404


def test_testar_mostra_resposta_e_trechos(cliente):
    r = cliente.post("/api/treinamento/testar", json={"pergunta": "Dá para cancelar?"}).json()
    assert r["intencao"] == "responder"
    assert r["fontes"] == ["Manual de produtos e serviços"]
    assert r["trechos"][0]["texto"].startswith("Cancelamento e alterações")
    assert r["trechos"][0]["cobertura"] == 1.0


def test_envio_de_txt_e_pdf(cliente):
    txt = cliente.post("/api/treinamento/documentos/arquivo",
                       files={"arquivo": ("tabela-de-frete.txt", b"Frete gratis para pedidos acima de 10 mil reais "
                                          b"na regiao metropolitana.", "text/plain")})
    assert txt.status_code == 201
    assert txt.json()["titulo"] == "tabela de frete"

    pdf = cliente.post("/api/treinamento/documentos/arquivo", data={"titulo": "Catalogo de puxadores"},
                       files={"arquivo": ("puxadores.pdf", pdf_com_texto("Puxador cava e puxador perfil dourado"
                                                                         " disponiveis em todas as linhas."),
                                          "application/pdf")})
    assert pdf.status_code == 201, pdf.text
    assert "Puxador cava" in pdf.json()["conteudo"]

    ruim = cliente.post("/api/treinamento/documentos/arquivo",
                        files={"arquivo": ("planilha.xlsx", b"abc", "application/octet-stream")})
    assert ruim.status_code == 422


def test_pergunta_sem_resposta_vira_pendencia(maria, cliente):
    maria.diz("vocês vendem colchão?")
    pendentes = cliente.get("/api/treinamento/pendentes").json()
    assert [(p["texto"], p["telefone"]) for p in pendentes] == [("vocês vendem colchão?", maria.telefone)]

    assert cliente.post(f"/api/treinamento/pendentes/{pendentes[0]['id']}/resolver").status_code == 204
    assert cliente.get("/api/treinamento/pendentes").json() == []


def test_pergunta_repetida_nao_duplica_pendencia(maria, joao, cliente):
    maria.diz("vocês vendem colchão?")
    joao.diz("Vocês vendem colchão??")
    assert len(cliente.get("/api/treinamento/pendentes").json()) == 1
