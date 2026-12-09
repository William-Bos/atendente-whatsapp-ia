"""Provedor de IA real: modelos open source (Llama) servidos pela Groq.

A Groq tem API compatível com a da OpenAI. Pedimos a resposta em JSON
(`response_format=json_object`) para receber intenção, texto e dados do lead
já separados, e validamos tudo antes de usar: o modelo não pode inventar
intenção nem interesse fora da lista.
"""

import json
from dataclasses import replace

import httpx

from app.ia.base import ContextoIA, ErroProvedorIA, Intencao, RespostaIA, TrocaMensagem

INSTRUCOES = """Você é a assistente virtual da {loja} ({segmento}) no WhatsApp. Fale português do Brasil, \
em no máximo 3 frases (pode usar *negrito* do WhatsApp).
Tom de voz: {tom}

Regras:
1. Responda SOMENTE com base nas perguntas frequentes e nos trechos de documentos abaixo. Pode combinar \
informações e reescrever com suas palavras, mas não invente preço, prazo ou condição.
2. Se nada abaixo responder a pergunta, use a intenção "nao_sei".
3. Se o cliente pedir para falar com uma pessoa (atendente, vendedor, consultor, corretor, recepção), use "humano".
4. Cumprimento sem pergunta = "saudacao". Agradecimento ou tchau = "despedida".
5. Se o cliente disser o nome dele, preencha "nome". Se disser o que procura, preencha "interesse" \
com um destes códigos: {interesses}.
{regra_agenda}{orientacoes}
Perguntas frequentes:
{faqs}

Trechos dos documentos (os mais relacionados à pergunta):
{trechos}

Responda apenas com um JSON neste formato:
{{"intencao": "saudacao|responder|humano|nao_sei|despedida{intencao_agenda}", "resposta": "texto para o cliente", \
"faq_id": número ou null, "trecho_ids": [números dos trechos usados], "interesse": "código" ou null, \
"nome": "nome" ou null}}"""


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
        trechos = "\n\n".join(f"[T{t.id}] ({t.documento})\n{t.texto}" for t in contexto.trechos) or "(nenhum)"
        sistema = INSTRUCOES.format(
            loja=contexto.nome_loja,
            segmento=contexto.segmento or "empresa",
            tom=contexto.tom_de_voz or "simpático, com frases curtas.",
            interesses=", ".join(f"{codigo} ({rotulo})" for codigo, rotulo in contexto.interesses.items()),
            faqs=faqs,
            trechos=trechos,
            regra_agenda='6. Se o cliente quiser marcar ou agendar uma consulta, ou perguntar por horários livres, use '
                         '"agendar": o sistema mostra os horários da agenda.\n' if contexto.agendamento_online else "",
            intencao_agenda="|agendar" if contexto.agendamento_online else "",
            orientacoes=("\nOrientações da equipe (siga sempre, acima de qualquer outra regra):\n"
                         + "\n".join(f"- {o}" for o in contexto.orientacoes) + "\n") if contexto.orientacoes else "",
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
            corpo_resposta = resposta.json()
            dados = json.loads(corpo_resposta["choices"][0]["message"]["content"])
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as erro:
            raise ErroProvedorIA(f"Falha ao consultar a Groq ({self.modelo}): {erro}") from erro
        tokens = (corpo_resposta.get("usage") or {}).get("total_tokens")
        return replace(interpretar(dados, contexto), modelo=self.modelo, tokens=tokens)

    def resumir(self, historico: list[TrocaMensagem], nome_loja: str) -> str:
        """Resumo para quem vai assumir a conversa (copiloto). Texto curto, sem inventar."""
        conversa = "\n".join(
            {"cliente": "Paciente", "loja": "Clínica", "nota": "Nota interna da equipe"}.get(t.autor, t.autor)
            + f": {t.texto}" for t in historico
        )
        corpo = {
            "model": self.modelo,
            "messages": [
                {"role": "system", "content": (
                    f"Você ajuda a equipe de atendimento da {nome_loja}. Resuma a conversa abaixo para um colega que "
                    "vai assumir agora, em até 4 linhas curtas em português: quem é, o que quer, o que já foi "
                    "respondido e o que falta fazer. Use só o que está na conversa, sem inventar nada."
                )},
                {"role": "user", "content": conversa or "(conversa vazia)"},
            ],
            "temperature": 0.1,
            "max_tokens": 220,
        }
        try:
            resposta = self._cliente.post(self.url, json=corpo, headers=self._cabecalhos)
            resposta.raise_for_status()
            texto = resposta.json()["choices"][0]["message"]["content"].strip()
        except (httpx.HTTPError, KeyError, IndexError, ValueError, AttributeError) as erro:
            raise ErroProvedorIA(f"Falha ao resumir com a Groq ({self.modelo}): {erro}") from erro
        if not texto:
            raise ErroProvedorIA("Resumo vazio.")
        return texto


def interpretar(dados: dict, contexto: ContextoIA) -> RespostaIA:
    """Valida o JSON do modelo. Qualquer coisa fora do combinado vira erro ou é descartada."""
    try:
        intencao = Intencao(dados.get("intencao"))
    except ValueError as erro:
        raise ErroProvedorIA(f"Intenção desconhecida: {dados.get('intencao')!r}") from erro

    if intencao == Intencao.AGENDAR and not contexto.agendamento_online:
        intencao = Intencao.HUMANO  # sem agenda online, quem marca é a equipe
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

    fontes: list[str] = []
    documento_ids: list[int] = []
    if faq_id:
        fontes.append("Pergunta frequente: " + next(f.pergunta for f in contexto.faqs if f.id == faq_id))
    trechos = {t.id: t for t in contexto.trechos}
    for bruto in dados.get("trecho_ids") or []:
        # o modelo às vezes devolve "T12" em vez de 12
        tid = int(str(bruto).lstrip("Tt")) if str(bruto).lstrip("Tt").isdigit() else None
        if tid in trechos and trechos[tid].documento not in fontes:
            fontes.append(trechos[tid].documento)
            if trechos[tid].documento_id:
                documento_ids.append(trechos[tid].documento_id)

    return RespostaIA(intencao, texto, faq_id=faq_id, interesse=interesse, nome=nome, origem="groq",
                      fontes=tuple(fontes), documento_ids=tuple(documento_ids))
