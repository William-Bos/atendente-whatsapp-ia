"""Estrutura do atendimento: filas, equipe, etiquetas e respostas rápidas."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import obter_configuracoes
from app.dominio.estados import EstadoConversa as E
from app.dominio.modelos_negocio import ModeloNegocio
from app.ia.texto import normalizar
from app.models import Atendente, Conversa, Etiqueta, Fila, Orientacao, RespostaRapida
from app.servicos import seguranca

PAPEIS = ("GESTOR", "ATENDENTE")
STATUS = ("ONLINE", "PAUSA", "OFFLINE")
MOTIVOS_ENCERRAMENTO = ("Agendou consulta", "Dúvida resolvida", "Orçamento enviado", "Paciente parou de responder",
                        "Não tinha interesse", "Outro")
CORES = ("azul", "verde", "ambar", "vermelho", "roxo", "rosa", "ciano", "cinza")


class DadosInvalidos(ValueError):
    pass


def semear_operacao(sessao: Session, modelo: ModeloNegocio, com_orientacoes: bool = True) -> None:
    """Cria filas, equipe, etiquetas e respostas rápidas do modelo pronto."""
    filas: dict[str, Fila] = {}
    for ordem, f in enumerate(modelo.filas):
        filas[f.nome] = Fila(nome=f.nome, descricao=f.descricao, cor=f.cor, ordem=ordem,
                             interesses=list(f.interesses), padrao=f.padrao, ativa=True)
        sessao.add(filas[f.nome])
    senha = seguranca.gerar_hash(obter_configuracoes().senha_inicial)
    for membro in modelo.equipe:
        sessao.add(Atendente(nome=membro.nome, email=f"{membro.usuario}@{modelo.dominio}", senha_hash=senha,
                             papel=membro.papel, status="OFFLINE", limite_conversas=5, ativo=True,
                             filas=[filas[n] for n in membro.filas]))
    for nome, cor in modelo.etiquetas:
        sessao.add(Etiqueta(nome=nome, cor=cor))
    for atalho, titulo, texto in modelo.respostas_rapidas:
        sessao.add(RespostaRapida(atalho=atalho, titulo=titulo, texto=texto))
    sessao.flush()
    if com_orientacoes:
        semear_orientacoes(sessao, modelo)


def semear_orientacoes(sessao: Session, modelo: ModeloNegocio) -> None:
    """Orientações prontas do modelo, já publicadas."""
    filas = {f.nome: f for f in sessao.scalars(select(Fila)).all()}
    for titulo, instrucao, gatilhos, fila in modelo.orientacoes:
        sessao.add(Orientacao(titulo=titulo, instrucao=instrucao, gatilhos=list(gatilhos),
                              fila_id=filas[fila].id if fila in filas else None, ativa=True, usos=0))
    sessao.flush()


# ------------------------------------------------------------------ filas

def fila_para_interesse(sessao: Session, interesse: str | None) -> Fila | None:
    """A fila que cuida do interesse do cliente; sem dono, a fila padrão."""
    filas = sessao.scalars(select(Fila).where(Fila.ativa.is_(True)).order_by(Fila.ordem, Fila.id)).all()
    if interesse:
        for fila in filas:
            if interesse in (fila.interesses or []):
                return fila
    return next((f for f in filas if f.padrao), filas[0] if filas else None)


def salvar_fila(sessao: Session, dados: dict, fila: Fila | None = None) -> Fila:
    nome = (dados.get("nome") or "").strip()
    if not nome:
        raise DadosInvalidos("Dê um nome para a fila.")
    repetida = sessao.scalar(select(Fila).where(func.lower(Fila.nome) == nome.lower()))
    if repetida and repetida is not fila:
        raise DadosInvalidos(f"Já existe a fila “{nome}”.")
    cor = dados.get("cor") or "azul"
    if cor not in CORES:
        raise DadosInvalidos("Cor inválida.")
    if fila is None:
        ordem = sessao.scalar(select(func.coalesce(func.max(Fila.ordem), -1))) + 1
        fila = Fila(ordem=ordem, ativa=True, padrao=False)
        sessao.add(fila)
    fila.nome, fila.cor = nome[:60], cor
    fila.descricao = (dados.get("descricao") or "").strip()[:200] or None
    fila.interesses = list(dict.fromkeys(dados.get("interesses") or []))
    if "ativa" in dados and dados["ativa"] is not None:
        fila.ativa = bool(dados["ativa"])
    if dados.get("padrao"):
        for outra in sessao.scalars(select(Fila).where(Fila.padrao.is_(True))).all():
            outra.padrao = False
        fila.padrao = True
    sessao.flush()
    # interesse só pode ter uma fila dona
    for outra in sessao.scalars(select(Fila).where(Fila.id != fila.id)).all():
        if set(outra.interesses or []) & set(fila.interesses):
            outra.interesses = [i for i in outra.interesses if i not in fila.interesses]
    if not sessao.scalar(select(func.count()).select_from(Fila).where(Fila.padrao.is_(True), Fila.ativa.is_(True))):
        fila.padrao = True
    if fila.padrao and not fila.ativa:
        raise DadosInvalidos("A fila padrão não pode ser desativada. Escolha outra como padrão antes.")
    sessao.flush()
    return fila


def remover_fila(sessao: Session, fila: Fila) -> None:
    if fila.padrao:
        raise DadosInvalidos("A fila padrão não pode ser apagada. Escolha outra como padrão antes.")
    ativas = sessao.scalar(select(func.count()).select_from(Conversa).where(
        Conversa.fila_id == fila.id, Conversa.estado.in_([E.FILA, E.HUMANO])))
    if ativas:
        raise DadosInvalidos(f"A fila tem {ativas} conversa(s) em andamento. Transfira antes de apagar.")
    sessao.delete(fila)
    sessao.flush()


# ------------------------------------------------------------------ equipe

def carga(sessao: Session, atendente_id: int) -> int:
    return sessao.scalar(select(func.count()).select_from(Conversa).where(
        Conversa.atendente_id == atendente_id, Conversa.estado == E.HUMANO)) or 0


def salvar_atendente(sessao: Session, dados: dict, atendente: Atendente | None = None) -> Atendente:
    nome = (dados.get("nome") or "").strip()
    email = (dados.get("email") or "").strip().lower()
    if not nome:
        raise DadosInvalidos("Preencha o nome.")
    if " " in email or email.count("@") != 1 or "." not in email.split("@")[-1]:
        raise DadosInvalidos("E-mail inválido.")
    repetido = sessao.scalar(select(Atendente).where(Atendente.email == email))
    if repetido and repetido is not atendente:
        raise DadosInvalidos("Já tem alguém com esse e-mail.")
    papel = dados.get("papel") or "ATENDENTE"
    if papel not in PAPEIS:
        raise DadosInvalidos("Papel inválido.")
    limite = int(dados.get("limite_conversas") or 5)
    if not 1 <= limite <= 30:
        raise DadosInvalidos("O limite de conversas simultâneas vai de 1 a 30.")
    filas = sessao.scalars(select(Fila).where(Fila.id.in_(dados.get("filas") or []))).all()
    senha = (dados.get("senha") or "").strip()
    if senha and len(senha) < 6:
        raise DadosInvalidos("A senha precisa ter pelo menos 6 caracteres.")
    if atendente is None:
        atendente = Atendente(status="OFFLINE", ativo=True,
                              senha_hash=seguranca.gerar_hash(senha or obter_configuracoes().senha_inicial))
        sessao.add(atendente)
    elif senha:
        atendente.senha_hash = seguranca.gerar_hash(senha)
    if atendente.id and atendente.papel == "GESTOR" and papel != "GESTOR":
        _garantir_outro_gestor(sessao, atendente)
    atendente.nome, atendente.email, atendente.papel = nome[:60], email[:120], papel
    atendente.limite_conversas = limite
    atendente.filas = list(filas)
    if "ativo" in dados and dados["ativo"] is not None:
        if not dados["ativo"] and atendente.ativo and atendente.papel == "GESTOR":
            _garantir_outro_gestor(sessao, atendente)
        atendente.ativo = bool(dados["ativo"])
        if not atendente.ativo:
            atendente.status = "OFFLINE"
    sessao.flush()
    return atendente


def _garantir_outro_gestor(sessao: Session, atendente: Atendente) -> None:
    outros = sessao.scalar(select(func.count()).select_from(Atendente).where(
        Atendente.papel == "GESTOR", Atendente.ativo.is_(True), Atendente.id != atendente.id))
    if not outros:
        raise DadosInvalidos("Precisa ficar pelo menos um gestor ativo.")


# ------------------------------------------------------------------ etiquetas e respostas rápidas

def salvar_etiqueta(sessao: Session, dados: dict, etiqueta: Etiqueta | None = None) -> Etiqueta:
    nome = (dados.get("nome") or "").strip()
    if not nome:
        raise DadosInvalidos("Dê um nome para a etiqueta.")
    repetida = sessao.scalar(select(Etiqueta).where(func.lower(Etiqueta.nome) == nome.lower()))
    if repetida and repetida is not etiqueta:
        raise DadosInvalidos(f"Já existe a etiqueta “{nome}”.")
    cor = dados.get("cor") or "cinza"
    if cor not in CORES:
        raise DadosInvalidos("Cor inválida.")
    if etiqueta is None:
        etiqueta = Etiqueta()
        sessao.add(etiqueta)
    etiqueta.nome, etiqueta.cor = nome[:40], cor
    sessao.flush()
    return etiqueta


def salvar_resposta_rapida(sessao: Session, dados: dict, resposta: RespostaRapida | None = None) -> RespostaRapida:
    atalho = normalizar((dados.get("atalho") or "").strip().lstrip("/")).replace(" ", "")
    titulo = (dados.get("titulo") or "").strip()
    texto = (dados.get("texto") or "").strip()
    if not atalho or not atalho.isalnum():
        raise DadosInvalidos("O atalho usa só letras e números, sem espaço (ex.: horarios).")
    if not titulo or not texto:
        raise DadosInvalidos("Preencha título e texto.")
    repetida = sessao.scalar(select(RespostaRapida).where(RespostaRapida.atalho == atalho))
    if repetida and repetida is not resposta:
        raise DadosInvalidos(f"O atalho /{atalho} já existe.")
    if resposta is None:
        resposta = RespostaRapida()
        sessao.add(resposta)
    resposta.atalho, resposta.titulo, resposta.texto = atalho[:30], titulo[:80], texto[:2000]
    sessao.flush()
    return resposta
