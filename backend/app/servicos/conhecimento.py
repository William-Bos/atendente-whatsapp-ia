"""Treinamento da IA: documentos da loja divididos em trechos e busca por relevância.

Como funciona a busca (RAG sem serviço externo):
1. Cada documento é dividido em trechos de ~600 caracteres, respeitando parágrafos e frases.
2. Cada trecho ganha um `tsvector` do PostgreSQL com o dicionário *portuguese*: palavras
   viram radicais ("parcelas", "parcelar" e "parcelamento" -> "parcel"), e o título do
   documento pesa mais que o corpo.
3. A pergunta do cliente vira uma consulta OU com as palavras que importam, e os trechos
   voltam ordenados por `ts_rank_cd` (densidade e proximidade dos termos). Um índice GIN
   deixa isso rápido mesmo com muitos documentos.
4. Os melhores trechos vão junto com a pergunta para a IA, que responde com base neles.
"""

import io
import re
from dataclasses import dataclass

from sqlalchemy import func, literal_column, select, text
from sqlalchemy.orm import Session

from app.ia.texto import normalizar
from app.models import Documento, Trecho

TAMANHO_TRECHO = 600
# Palavras que não ajudam a achar o assunto da pergunta
PALAVRAS_VAZIAS = set(
    ["a", "agora", "ai", "ainda", "antes", "aqui", "as", "ate", "aurora", "bem", "boa", "bom", "com", "como", "consigo", "da", "das", "de", "depois", "dia", "do", "dos", "e", "ela", "ele", "em", "essa", "esse", "esta", "estao", "este", "eu", "faz", "fazem", "fazer", "gostaria", "ha", "isso", "ja", "la", "lhe", "lo", "loja", "mais", "mas", "me", "meu", "minha", "muito", "na", "nao", "nas", "no", "noite", "nos", "o", "oferece", "oferecem", "oi", "ola", "onde", "os", "ou", "para", "pode", "podem", "por", "posso", "pra", "pro", "quais", "qual", "quando", "quanto", "quantos", "que", "queria", "quero", "saber", "sao", "se", "sem", "ser", "seu", "sim", "sobre", "sua", "tambem", "tarde", "te", "tem", "tenho", "ter", "trabalha", "trabalham", "tudo", "um", "uma", "umas", "uns", "vai", "vcs", "vende", "vendem", "vendemos", "vender", "voce", "voces", "vou"]
)
JUNTAR_ATE = 80  # parágrafo curto (ex.: um título sozinho) gruda no próximo
EXTENSOES_ACEITAS = {".txt", ".md", ".pdf"}


@dataclass(frozen=True)
class TrechoEncontrado:
    id: int
    documento_id: int
    documento: str
    texto: str
    relevancia: float
    termos_encontrados: int
    total_termos: int

    @property
    def cobertura(self) -> float:
        """Fração das palavras importantes da pergunta que aparecem no trecho."""
        return self.termos_encontrados / self.total_termos if self.total_termos else 0.0


class ArquivoInvalido(Exception):
    pass


def termos_relevantes(texto: str) -> list[str]:
    """Palavras que ajudam a buscar (sem acento, sem palavras vazias, sem repetir)."""
    vistos: list[str] = []
    for palavra in normalizar(texto).split():
        if len(palavra) > 2 and palavra not in PALAVRAS_VAZIAS and palavra not in vistos:
            vistos.append(palavra)
    return vistos


def dividir_em_trechos(texto: str, tamanho: int = TAMANHO_TRECHO) -> list[str]:
    """Junta parágrafos até ~`tamanho` caracteres; parágrafo grande demais é quebrado por frases."""
    paragrafos = [p.strip() for p in re.split(r"\n\s*\n", texto.replace("\r", "")) if p.strip()]
    pedacos: list[str] = []
    for paragrafo in paragrafos:
        if len(paragrafo) <= tamanho:
            pedacos.append(paragrafo)
            continue
        frase_atual = ""
        for frase in re.split(r"(?<=[.!?])\s+", paragrafo):
            if frase_atual and len(frase_atual) + len(frase) + 1 > tamanho:
                pedacos.append(frase_atual)
                frase_atual = frase
            else:
                frase_atual = f"{frase_atual} {frase}".strip()
        if frase_atual:
            pedacos.append(frase_atual)

    # Cada parágrafo é um assunto; só junta quando o anterior é curto demais para fazer sentido sozinho.
    trechos: list[str] = []
    atual = ""
    for pedaco in pedacos:
        if atual and (len(atual) >= JUNTAR_ATE or len(atual) + len(pedaco) + 2 > tamanho):
            trechos.append(atual)
            atual = pedaco
        else:
            atual = f"{atual}\n\n{pedaco}".strip()
    if atual:
        trechos.append(atual)
    return trechos


def extrair_texto(nome_arquivo: str, conteudo: bytes) -> str:
    extensao = ("." + nome_arquivo.rsplit(".", 1)[-1].lower()) if "." in nome_arquivo else ""
    if extensao not in EXTENSOES_ACEITAS:
        raise ArquivoInvalido("Envie um arquivo .txt, .md ou .pdf.")
    if extensao == ".pdf":
        from pypdf import PdfReader

        try:
            leitor = PdfReader(io.BytesIO(conteudo))
            texto = "\n\n".join((pagina.extract_text() or "") for pagina in leitor.pages)
        except Exception as erro:  # pypdf lança vários tipos para PDF corrompido
            raise ArquivoInvalido("Não foi possível ler este PDF.") from erro
    else:
        try:
            texto = conteudo.decode("utf-8")
        except UnicodeDecodeError:
            texto = conteudo.decode("latin-1")
    texto = texto.strip()
    if len(texto) < 20:
        raise ArquivoInvalido("O arquivo não tem texto suficiente (PDF escaneado como imagem não funciona).")
    return texto


def vetor_busca(titulo: str, texto: str):
    """Título com peso A, corpo com peso B, ambos sem acento e com radicais em português."""
    return func.setweight(func.to_tsvector("portuguese", normalizar(titulo)), literal_column("'A'")).op("||")(
        func.setweight(func.to_tsvector("portuguese", normalizar(texto)), literal_column("'B'"))
    )


def indexar_documento(sessao: Session, documento: Documento) -> None:
    """(Re)cria os trechos de um documento. Chamar sempre que título ou conteúdo mudar."""
    for trecho in list(documento.trechos):
        sessao.delete(trecho)
    sessao.flush()
    for ordem, pedaco in enumerate(dividir_em_trechos(documento.conteudo)):
        sessao.add(
            Trecho(documento_id=documento.id, ordem=ordem, texto=pedaco, busca=vetor_busca(documento.titulo, pedaco))
        )
    sessao.flush()
    sessao.expire(documento, ["trechos"])


def buscar_trechos(sessao: Session, pergunta: str, limite: int = 3) -> list[TrechoEncontrado]:
    termos = termos_relevantes(pergunta)[:12]
    if not termos:
        return []
    # Cada termo vai como parâmetro; to_tsquery aplica o mesmo radical usado na indexação.
    parametros: dict = {f"t{i}": termo for i, termo in enumerate(termos)}
    parametros["consulta"] = " | ".join(termos)  # só letras e números (normalizar remove o resto)
    parametros["limite"] = limite
    encontrados = " + ".join(f"(t.busca @@ to_tsquery('portuguese', :t{i}))::int" for i in range(len(termos)))
    consulta = text(f"""
        SELECT t.id, t.documento_id, d.titulo, t.texto,
               ts_rank_cd(t.busca, q) AS relevancia, {encontrados} AS termos_encontrados
        FROM trecho t
        JOIN documento d ON d.id = t.documento_id
        CROSS JOIN to_tsquery('portuguese', :consulta) AS q
        WHERE d.ativo AND t.busca @@ q
        ORDER BY termos_encontrados DESC, relevancia DESC, t.id
        LIMIT :limite
    """)
    return [
        TrechoEncontrado(
            linha.id,
            linha.documento_id,
            linha.titulo,
            linha.texto,
            round(float(linha.relevancia), 4),
            linha.termos_encontrados,
            len(termos),
        )
        for linha in sessao.execute(consulta, parametros).all()
    ]


def total_trechos(sessao: Session) -> int:
    return sessao.scalar(select(func.count()).select_from(Trecho)) or 0
