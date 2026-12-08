"""Provedor de IA simulado: regras simples e previsíveis, sem chamar API nenhuma.

Serve para rodar o projeto sem chave da Groq, nos testes automatizados e como
reserva quando a Groq está fora do ar.
"""

import re

from app.ia.base import ContextoIA, FaqContexto, Intencao, RespostaIA
from app.ia.texto import normalizar, palavras

PEDIDO_HUMANO = re.compile(
    r"\b(atendente|humano|pessoa|vendedor|vendedora|consultor|consultora|alguem|gente de verdade)\b"
)
SAUDACOES = {"oi", "ola", "oie", "opa", "bom dia", "boa tarde", "boa noite", "eai", "e ai", "hello"}
DESPEDIDAS = re.compile(r"\b(obrigad[oa]|valeu|tchau|ate mais|brigad[oa])\b")
NOME = re.compile(
    r"\b(?:meu nome [eé]|me chamo|aqui [eé] o|aqui [eé] a|sou o|sou a)\s+([a-zà-ÿ]+(?: [a-zà-ÿ]+)?)", re.IGNORECASE
)

# Palavras que indicam cada ambiente (código de INTERESSES)
SINONIMOS_INTERESSE: dict[str, set[str]] = {
    "cozinha": {"cozinha", "cozinhas", "armario de cozinha"},
    "dormitorio": {"dormitorio", "quarto", "guarda roupa", "guarda roupas", "cama"},
    "closet": {"closet"},
    "banheiro": {"banheiro", "gabinete", "lavabo"},
    "sala": {"sala", "rack", "painel de tv", "home theater", "estante"},
    "home_office": {"home office", "escritorio", "escrivaninha", "mesa de trabalho"},
    "area_servico": {"lavanderia", "area de servico"},
}
PALAVRAS_IGNORADAS = {"de", "da", "do", "a", "o", "e", "que", "para", "pra", "voces", "vcs", "um", "uma", "tem"}


class ProvedorSimulado:
    nome = "simulado"

    def responder(self, contexto: ContextoIA) -> RespostaIA:
        texto = normalizar(contexto.mensagem)
        nome = extrair_nome(contexto.mensagem)
        interesse = identificar_interesse(texto)

        if PEDIDO_HUMANO.search(texto):
            return RespostaIA(Intencao.HUMANO, "Claro! Vou te passar para um dos nossos consultores.",
                              interesse=interesse, nome=nome)

        comeca_com_saudacao = any(texto == s or texto.startswith(s + " ") for s in SAUDACOES)
        if comeca_com_saudacao and len(texto.split()) <= 3:
            return RespostaIA(Intencao.SAUDACAO, "", nome=nome)

        if DESPEDIDAS.search(texto) and len(texto.split()) <= 5:
            return RespostaIA(Intencao.DESPEDIDA, "Por nada! Se precisar, é só chamar por aqui. 😊", nome=nome)

        faq, pontos_faq = melhor_faq(texto, contexto)
        trecho = melhor_trecho(contexto)
        # Uma palavra-chave solta numa pergunta frequente perde para um trecho que cobre quase toda a pergunta
        if (faq is not None and pontos_faq < 2 and trecho is not None
                and trecho.cobertura >= TRECHO_FORTE and trecho.termos_encontrados >= 2):
            faq = None
        if faq is not None:
            return RespostaIA(Intencao.RESPONDER, faq.resposta, faq_id=faq.id, interesse=interesse, nome=nome,
                              fontes=(f"Pergunta frequente: {faq.pergunta}",))

        if trecho is not None:
            return RespostaIA(Intencao.RESPONDER, resumir_trecho(trecho.texto, contexto.mensagem),
                              interesse=interesse, nome=nome, fontes=(trecho.documento,),
                              documento_ids=(trecho.documento_id,) if trecho.documento_id else ())

        if nome and not interesse:
            primeiro = nome.split()[0].capitalize()
            return RespostaIA(Intencao.RESPONDER, f"Prazer, {primeiro}! Em que posso te ajudar?", nome=nome)

        if interesse:
            rotulo = contexto.interesses[interesse]
            return RespostaIA(
                Intencao.RESPONDER,
                f"Ótimo, anotei seu interesse em *{rotulo}*! Fazemos o projeto 3D sem custo. "
                "Quer saber de prazo, pagamento ou já marcar a medição com um consultor?",
                interesse=interesse,
                nome=nome,
            )

        if comeca_com_saudacao:  # "boa noite, tudo bem?" sem pergunta conhecida
            return RespostaIA(Intencao.SAUDACAO, "", nome=nome)

        return RespostaIA(Intencao.NAO_SEI, "", nome=nome)


def extrair_nome(texto: str) -> str | None:
    achado = NOME.search(texto)
    if not achado:
        return None
    partes = [p for p in achado.group(1).split() if normalizar(p) not in PALAVRAS_IGNORADAS | {"quero", "gostaria"}]
    return " ".join(p.capitalize() for p in partes) or None


def identificar_interesse(texto_normalizado: str) -> str | None:
    for codigo, sinonimos in SINONIMOS_INTERESSE.items():
        if any(re.search(rf"\b{s}\b", texto_normalizado) for s in sinonimos):
            return codigo
    return None


def melhor_faq(texto_normalizado: str, contexto: ContextoIA) -> tuple[FaqContexto | None, int]:
    """Pontua cada pergunta frequente pelas palavras-chave encontradas na mensagem.

    Palavra-chave composta ("prazo de entrega") vale 2 pontos; simples vale 1.
    Sem nenhum ponto, a IA não sabe responder; em empate, vence a primeira da base.
    """
    termos = palavras(texto_normalizado) - PALAVRAS_IGNORADAS
    pontuadas = []
    for faq in contexto.faqs:
        pontos = 0
        for chave in faq.palavras_chave:
            chave_norm = normalizar(chave)
            if " " in chave_norm:
                if chave_norm in texto_normalizado:
                    pontos += 2
            elif chave_norm in termos:
                pontos += 1
        if pontos:
            pontuadas.append((pontos, faq))
    if not pontuadas:
        return None, 0
    pontuadas.sort(key=lambda p: p[0], reverse=True)
    return pontuadas[0][1], pontuadas[0][0]


COBERTURA_MINIMA = 0.5
TRECHO_FORTE = 0.75


def melhor_trecho(contexto: ContextoIA):
    """Usa o trecho mais bem colocado na busca, se ele cobrir pelo menos metade da pergunta."""
    candidatos = [t for t in contexto.trechos if t.cobertura >= COBERTURA_MINIMA]
    return max(candidatos, key=lambda t: t.cobertura, default=None)


def resumir_trecho(texto: str, pergunta: str, max_frases: int = 2) -> str:
    """Resposta extrativa: as frases do trecho que mais têm a ver com a pergunta, na ordem original.

    Compara pelo começo das palavras (5 letras), um radical simples: "ripados" ~ "ripado".
    """
    linhas = texto.strip().split("\n")
    corpo = " ".join(linhas[1:]) if len(linhas) > 1 and len(linhas[0]) < 60 else " ".join(linhas)
    frases = [f.strip() for f in re.split(r"(?<=[.!?])\s+", corpo) if f.strip()]
    radicais = {p[:5] for p in palavras(pergunta) if len(p) > 2} - {p[:5] for p in PALAVRAS_IGNORADAS}

    def pontos(frase: str) -> int:
        return len(radicais & {p[:5] for p in palavras(frase)})

    escolhidas = sorted(sorted(range(len(frases)), key=lambda i: -pontos(frases[i]))[:max_frases])
    return " ".join(frases[i] for i in escolhidas)
