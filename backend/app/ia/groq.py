"""Provedor de IA real: modelos open source (Llama) servidos pela Groq.

A Groq tem API compatível com a da OpenAI. Pedimos a resposta em JSON
(`response_format=json_object`) para receber intenção, texto e dados do lead
já separados, e validamos tudo antes de usar: o modelo não pode inventar
intenção nem interesse fora da lista.
"""

import json

import httpx

from app.ia.base import ContextoIA, ErroProvedorIA, Intencao, RespostaIA

INSTRUCOES = """Você é a assistente virtual da {loja} no WhatsApp. Fale português do Brasil, \
com frases curtas, simpáticas e no máximo 3 frases (pode usar *negrito* do WhatsApp).

Regras:
1. Responda SOMENTE com base nas perguntas frequentes abaixo. Não invente preço, prazo ou condição.
2. Se a pergunta não estiver coberta pelas perguntas frequentes, use a intenção "nao_sei".
3. Se o cliente pedir para falar com pessoa, atendente, vendedor ou consultor, use "humano".
4. Cumprimento sem pergunta = "saudacao". Agradecimento ou tchau = "despedida".
5. Se o cliente disser o nome dele, preencha "nome". Se citar um ambiente, preencha "interesse" \
com um destes códigos: {interesses}.

Perguntas frequentes:
{faqs}

Responda apenas com um JSON neste formato:
{{"intencao": "saudacao|responder|humano|nao_sei|despedida", "resposta": "texto para o cliente", \
"faq_id": número ou null, "interesse": "código" ou null, "nome": "nome" ou null}}"""


class ProvedorGroq:
    nome = "groq"

    def __init__(self, api_key: str, modelo: str, url: str, timeout: float = 15.0,
                 cliente: httpx.Client | None = None):
        self.modelo = modelo
        self.url = url
        self._cliente = cliente or httpx.Client(timeout=timeout)
        self._cabecalhos = {"Authorization": f"Bearer {api_key}"}

    def montar_mensagens(self, contexto: ContextoIA) -> list[dict]:
        faqs = "\n".join(f"[{f.id}] {f.pergunta}\n{f.resposta}" for f in contexto.faqs)
        sistema = INSTRUCOES.format(
            loja=contexto.nome_loja,
            interesses=", ".join(contexto.interesses),
            faqs=faqs,
        )
        if contexto.nome_cliente:
            sistema += f"\n\nO cliente se chama {contexto.nome_cliente}."
        mensagens = [{"role": "system", "content": sistema}]
        for troca in contexto.historico[-8:]:
            papel = "user" if troca.autor == "cliente" else "assistant"
            mensagens.append({"role": papel, "content": troca.texto})
        mensagens.append({"role": "user", "content": contexto.mensagem})
        return mensagens

    def responder(self, contexto: ContextoIA) -> RespostaIA:
        corpo = {
            "model": self.modelo,
            "messages": self.montar_mensagens(contexto),
            "temperature": 0.2,
            "max_tokens": 400,
            "response_format": {"type": "json_object"},
        }
        try:
            resposta = self._cliente.post(self.url, json=corpo, headers=self._cabecalhos)
            resposta.raise_for_status()
            conteudo = resposta.json()["choices"][0]["message"]["content"]
            dados = json.loads(conteudo)
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as erro:
            raise ErroProvedorIA(f"Falha ao consultar a Groq: {erro}") from erro
        return interpretar(dados, contexto)


def interpretar(dados: dict, contexto: ContextoIA) -> RespostaIA:
    """Valida o JSON do modelo. Qualquer coisa fora do combinado vira erro ou é descartada."""
    try:
        intencao = Intencao(dados.get("intencao"))
    except ValueError as erro:
        raise ErroProvedorIA(f"Intenção desconhecida: {dados.get('intencao')!r}") from erro

    texto = str(dados.get("resposta") or "").strip()
    if intencao in (Intencao.RESPONDER, Intencao.DESPEDIDA) and not texto:
        raise ErroProvedorIA("O modelo não mandou texto de resposta.")

    ids_validos = {f.id for f in contexto.faqs}
    faq_id = dados.get("faq_id")
    faq_id = faq_id if isinstance(faq_id, int) and faq_id in ids_validos else None

    interesse = dados.get("interesse")
    interesse = interesse if interesse in contexto.interesses else None

    nome = dados.get("nome")
    nome = nome.strip()[:120] if isinstance(nome, str) and nome.strip() else None

    return RespostaIA(intencao, texto, faq_id=faq_id, interesse=interesse, nome=nome, origem="groq")
