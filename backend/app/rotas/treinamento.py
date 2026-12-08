"""Treinamento da IA: documentos, teste de perguntas e perguntas que a IA não soube."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func, select

from app.config import obter_configuracoes
from app.dependencias import SessaoDep, obter_ia
from app.dominio.leads import INTERESSES
from app.ia.base import ContextoIA, FaqContexto, Intencao, ProvedorIA, TrechoContexto
from app.models import Documento, Faq, PerguntaPendente, Trecho
from app.schemas import (
    DocumentoAtualizacao,
    DocumentoDetalhe,
    DocumentoIn,
    DocumentoResumo,
    PerguntaPendenteOut,
    TesteIn,
    TesteOut,
    TrechoEncontradoOut,
    TrechoOut,
)
from app.servicos.conhecimento import ArquivoInvalido, buscar_trechos, extrair_texto, indexar_documento

rotas = APIRouter(prefix="/api/treinamento", tags=["treinamento da IA"])

TAMANHO_MAXIMO_ARQUIVO = 5 * 1024 * 1024


def _resumo(sessao, documento: Documento) -> DocumentoResumo:
    total = sessao.scalar(select(func.count()).select_from(Trecho).where(Trecho.documento_id == documento.id))
    return DocumentoResumo(
        id=documento.id, titulo=documento.titulo, nome_arquivo=documento.nome_arquivo, ativo=documento.ativo,
        criado_em=documento.criado_em, caracteres=len(documento.conteudo), total_trechos=total or 0,
    )


def _detalhe(sessao, documento: Documento) -> DocumentoDetalhe:
    sessao.refresh(documento)
    return DocumentoDetalhe(
        **_resumo(sessao, documento).model_dump(),
        conteudo=documento.conteudo,
        trechos=[TrechoOut.model_validate(t) for t in documento.trechos],
    )


def _buscar(sessao, documento_id: int) -> Documento:
    documento = sessao.get(Documento, documento_id)
    if documento is None:
        raise HTTPException(404, "Documento não encontrado.")
    return documento


@rotas.get("/documentos", response_model=list[DocumentoResumo])
def listar_documentos(sessao: SessaoDep):
    return [_resumo(sessao, d) for d in sessao.scalars(select(Documento).order_by(Documento.id)).all()]


@rotas.get("/documentos/{documento_id}", response_model=DocumentoDetalhe)
def detalhar_documento(documento_id: int, sessao: SessaoDep):
    return _detalhe(sessao, _buscar(sessao, documento_id))


@rotas.post("/documentos", response_model=DocumentoDetalhe, status_code=201)
def criar_documento(corpo: DocumentoIn, sessao: SessaoDep):
    """Texto colado no painel (catálogo, política de troca, roteiro de vendas...)."""
    documento = Documento(titulo=corpo.titulo.strip(), conteudo=corpo.conteudo.strip(), ativo=corpo.ativo)
    sessao.add(documento)
    sessao.flush()
    indexar_documento(sessao, documento)
    sessao.commit()
    return _detalhe(sessao, documento)


@rotas.post("/documentos/arquivo", response_model=DocumentoDetalhe, status_code=201)
async def enviar_arquivo(sessao: SessaoDep, arquivo: Annotated[UploadFile, File()],
                         titulo: Annotated[str | None, Form()] = None):
    """Arquivo .txt, .md ou .pdf (com texto, não escaneado). O texto é extraído e indexado."""
    conteudo = await arquivo.read(TAMANHO_MAXIMO_ARQUIVO + 1)
    if len(conteudo) > TAMANHO_MAXIMO_ARQUIVO:
        raise HTTPException(413, "Arquivo maior que 5 MB.")
    nome = arquivo.filename or "documento.txt"
    try:
        texto = extrair_texto(nome, conteudo)
    except ArquivoInvalido as erro:
        raise HTTPException(422, str(erro)) from erro
    titulo_final = (titulo or "").strip() or nome.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").strip()
    documento = Documento(titulo=titulo_final[:150], conteudo=texto, nome_arquivo=nome[:200], ativo=True)
    sessao.add(documento)
    sessao.flush()
    indexar_documento(sessao, documento)
    sessao.commit()
    return _detalhe(sessao, documento)


@rotas.patch("/documentos/{documento_id}", response_model=DocumentoDetalhe)
def atualizar_documento(documento_id: int, corpo: DocumentoAtualizacao, sessao: SessaoDep):
    documento = _buscar(sessao, documento_id)
    dados = corpo.model_dump(exclude_unset=True, exclude_none=True)
    for campo, valor in dados.items():
        setattr(documento, campo, valor.strip() if isinstance(valor, str) else valor)
    if "titulo" in dados or "conteudo" in dados:
        indexar_documento(sessao, documento)
    sessao.commit()
    return _detalhe(sessao, documento)


@rotas.delete("/documentos/{documento_id}", status_code=204)
def remover_documento(documento_id: int, sessao: SessaoDep):
    sessao.delete(_buscar(sessao, documento_id))
    sessao.commit()


@rotas.post("/testar", response_model=TesteOut)
def testar(corpo: TesteIn, sessao: SessaoDep, ia: Annotated[ProvedorIA, Depends(obter_ia)]):
    """Pergunta de teste: mostra o que a IA responderia e quais trechos a busca encontrou."""
    trechos = buscar_trechos(sessao, corpo.pergunta)
    faqs = sessao.scalars(select(Faq).where(Faq.ativo.is_(True)).order_by(Faq.id)).all()
    resposta = ia.responder(ContextoIA(
        nome_loja=obter_configuracoes().nome_loja,
        mensagem=corpo.pergunta,
        faqs=[FaqContexto(f.id, f.pergunta, f.resposta, f.palavras_chave) for f in faqs],
        interesses=INTERESSES,
        trechos=[TrechoContexto(t.id, t.documento, t.texto, t.cobertura, t.termos_encontrados) for t in trechos],
    ))
    texto = resposta.texto or {
        Intencao.SAUDACAO: "(cumprimento: o bot mostra o menu de ambientes)",
        Intencao.HUMANO: "(pedido de atendente: a conversa vai para a fila)",
        Intencao.NAO_SEI: "(a IA não sabe: pede para reformular e, na 2ª vez, chama um consultor)",
    }.get(resposta.intencao, "")
    return TesteOut(
        intencao=resposta.intencao,
        resposta=texto,
        origem=resposta.origem,
        fontes=list(resposta.fontes),
        trechos=[
            TrechoEncontradoOut(id=t.id, documento=t.documento, texto=t.texto, relevancia=t.relevancia,
                                cobertura=round(t.cobertura, 2))
            for t in trechos
        ],
    )


@rotas.get("/pendentes", response_model=list[PerguntaPendenteOut])
def perguntas_pendentes(sessao: SessaoDep):
    return sessao.scalars(
        select(PerguntaPendente).where(PerguntaPendente.resolvida.is_(False)).order_by(PerguntaPendente.id.desc())
    ).all()


@rotas.post("/pendentes/{pendente_id}/resolver", status_code=204)
def resolver_pendente(pendente_id: int, sessao: SessaoDep):
    """Marca como resolvida (depois de ensinar a resposta, ou para descartar)."""
    pendente = sessao.get(PerguntaPendente, pendente_id)
    if pendente is None:
        raise HTTPException(404, "Pergunta não encontrada.")
    pendente.resolvida = True
    sessao.commit()
