"""Configurações do negócio: ler, salvar e aplicar um modelo pronto."""

import re

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.dominio.modelos_negocio import MODELO_PADRAO, MODELOS
from app.dominio.negocio import PerfilNegocio, expediente_de_json, perfil_de_dados
from app.ia.texto import normalizar
from app.models import Documento, Faq, Negocio
from app.servicos.conhecimento import indexar_documento
from app.servicos.operacao import semear_operacao

CAMPOS_TEXTO = ("nome", "segmento", "tom_de_voz", "cargo_atendente", "emoji", "apresentacao", "pergunta_menu",
                "resposta_interesse")


class ConfiguracaoInvalida(ValueError):
    pass


def carregar(sessao: Session) -> PerfilNegocio:
    linha = sessao.get(Negocio, 1)
    if linha is None:  # banco recém-criado sem a migração de seed: usa o modelo padrão
        return perfil_de_dados({"modelo": MODELO_PADRAO, **MODELOS[MODELO_PADRAO].perfil})
    return perfil_de_dados({"modelo": linha.modelo, **linha.dados})


def dados_atuais(sessao: Session) -> dict:
    linha = sessao.get(Negocio, 1)
    if linha is None:
        return {"modelo": MODELO_PADRAO, **MODELOS[MODELO_PADRAO].perfil}
    return {"modelo": linha.modelo, **{k: v for k, v in linha.dados.items() if k != "atendentes"}}


def validar(dados: dict) -> dict:
    """Confere e normaliza o que veio da tela. Devolve só os campos conhecidos."""
    limpo: dict = {}
    for campo in CAMPOS_TEXTO:
        valor = str(dados.get(campo) or "").strip()
        if not valor and campo != "emoji":
            raise ConfiguracaoInvalida(f"Preencha o campo {campo}.")
        limpo[campo] = valor
    if "{interesse}" not in limpo["resposta_interesse"]:
        raise ConfiguracaoInvalida("A resposta ao interesse precisa ter {interesse}, onde entra o que o cliente "
                                   "escolheu.")

    interesses = []
    codigos: set[str] = set()
    for item in dados.get("interesses") or []:
        rotulo = str(item.get("rotulo") or "").strip()
        if not rotulo:
            continue
        codigo = str(item.get("codigo") or "").strip() or re.sub(r"[^a-z0-9]+", "_", normalizar(rotulo)).strip("_")
        codigo = codigo[:30]
        if codigo in codigos:
            raise ConfiguracaoInvalida(f"O interesse “{rotulo}” está repetido.")
        codigos.add(codigo)
        palavras = [normalizar(p).strip() for p in item.get("palavras") or [] if p and normalizar(p).strip()]
        interesses.append({"codigo": codigo, "rotulo": rotulo[:24], "palavras": palavras or [normalizar(rotulo)]})
    if not interesses:
        raise ConfiguracaoInvalida("Cadastre pelo menos uma opção do que o cliente procura.")
    if len(interesses) > 9:  # lista do WhatsApp: até 10 linhas, uma fica para "Falar com atendente"
        raise ConfiguracaoInvalida("O WhatsApp mostra no máximo 9 opções além de “Falar com atendente”.")
    limpo["interesses"] = interesses
    limpo["agendamento_online"] = bool(dados.get("agendamento_online"))

    expediente = dados.get("expediente") or {}
    try:
        horarios = expediente_de_json(expediente)
    except (TypeError, ValueError) as erro:
        raise ConfiguracaoInvalida("Horário inválido: use HH:MM.") from erro
    for dia, (abre, fecha) in horarios.items():
        if not 0 <= dia <= 6:
            raise ConfiguracaoInvalida("Dia da semana inválido.")
        if abre >= fecha:
            raise ConfiguracaoInvalida("O horário de abertura precisa ser antes do fechamento.")
    limpo["expediente"] = {str(d): [a.strftime("%H:%M"), f.strftime("%H:%M")]
                           for d, (a, f) in sorted(horarios.items())}
    return limpo


def salvar(sessao: Session, dados: dict) -> PerfilNegocio:
    limpo = validar(dados)
    linha = sessao.get(Negocio, 1)
    if linha is None:
        linha = Negocio(id=1, modelo=MODELO_PADRAO)
        sessao.add(linha)
    # `modelo` continua apontando o modelo de origem (personas do simulador, exemplos);
    # `editado` diz se o perfil já não é igual ao do modelo pronto.
    limpo["editado"] = validar(MODELOS[linha.modelo].perfil) != limpo if linha.modelo in MODELOS else True
    linha.dados = limpo
    sessao.flush()
    return carregar(sessao)


def aplicar_modelo(sessao: Session, codigo: str) -> PerfilNegocio:
    """Troca o negócio inteiro: perfil, perguntas frequentes e documentos.

    Conversas, leads, memória, pendências, provas, equipe, filas e etiquetas são apagados, porque falam do
    negócio anterior. A equipe nova entra com a senha inicial (`SENHA_INICIAL`).
    """
    modelo = MODELOS.get(codigo)
    if modelo is None:
        raise ConfiguracaoInvalida(f"Modelo desconhecido: {codigo}.")
    sessao.execute(text(
        "TRUNCATE evento_conversa, mensagem, conversa_etiqueta, conversa, lead, pergunta_pendente, memoria_resposta,"
        " rodada_prova, trecho, documento, faq, sessao_login, atendente_fila, atendente, fila, etiqueta,"
        " resposta_rapida, orientacao, agendamento RESTART IDENTITY CASCADE"
    ))
    sessao.expunge_all()  # objetos carregados antes do TRUNCATE não existem mais
    semear_operacao(sessao, modelo)
    for pergunta, resposta, palavras in modelo.faqs:
        sessao.add(Faq(pergunta=pergunta, resposta=resposta, palavras_chave=palavras, ativo=True))
    documento = Documento(titulo=modelo.documento_titulo, conteudo=modelo.documento)
    sessao.add(documento)
    sessao.flush()
    indexar_documento(sessao, documento)

    linha = sessao.get(Negocio, 1)
    if linha is None:
        sessao.add(Negocio(id=1, modelo=codigo, dados=dict(modelo.perfil)))
    else:
        linha.modelo, linha.dados = codigo, dict(modelo.perfil)
    sessao.flush()
    return carregar(sessao)
