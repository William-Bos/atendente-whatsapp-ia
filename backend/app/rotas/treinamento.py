"""Treinamento da IA: documentos, teste de perguntas e perguntas que a IA não soube."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import func, select

from app.dependencias import RelogioDep, SessaoDep, obter_ia
from app.dominio.negocio import dados_para_ia
from app.ia.base import ContextoIA, FaqContexto, Intencao, ProvedorIA, TrechoContexto
from app.models import Documento, Faq, MemoriaResposta, PerguntaPendente, Trecho
from app.schemas import (
    AvaliarTesteIn,
    DocumentoAtualizacao,
    DocumentoDetalhe,
    DocumentoIn,
    DocumentoResumo,
    EnsinarIn,
    MemoriaAtualizacao,
    MemoriaOut,
    PerguntaPendenteOut,
    TesteIn,
    TesteOut,
    TrechoEncontradoOut,
    TrechoOut,
)
from app.servicos import copiloto, memoria, negocio, orientacoes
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
    if "conteudo" in dados or dados.get("ativo") is False:
        motivo = f"Documento alterado: {documento.titulo}"
        memoria.invalidar_por_fonte(sessao, documento_id=documento.id, motivo=motivo)
    sessao.commit()
    return _detalhe(sessao, documento)


@rotas.delete("/documentos/{documento_id}", status_code=204)
def remover_documento(documento_id: int, sessao: SessaoDep):
    documento = _buscar(sessao, documento_id)
    memoria.invalidar_por_fonte(sessao, documento_id=documento.id, motivo=f"Documento removido: {documento.titulo}")
    sessao.delete(documento)
    sessao.commit()


@rotas.post("/testar", response_model=TesteOut)
def testar(corpo: TesteIn, sessao: SessaoDep, ia: Annotated[ProvedorIA, Depends(obter_ia)]):
    """Pergunta de teste: mostra o que o bot responderia, de onde veio e quais trechos a busca achou."""
    trechos = buscar_trechos(sessao, corpo.pergunta)
    trechos_out = [
        TrechoEncontradoOut(id=t.id, documento=t.documento, texto=t.texto, relevancia=t.relevancia,
                            cobertura=round(t.cobertura, 2))
        for t in trechos
    ]
    regras = orientacoes.publicadas(sessao, incluir_rascunhos=corpo.incluir_rascunhos)
    achou = orientacoes.encaminhamento(regras, corpo.pergunta)
    if achou is not None:
        orientacao, fila = achou
        return TesteOut(intencao="encaminhar", resposta=f"(a conversa vai direto para a fila {fila.nome})",
                        origem="orientacao", fontes=[], orientacao=orientacao.titulo, fila=fila.nome,
                        trechos=trechos_out)
    lembrada = memoria.buscar(sessao, corpo.pergunta)
    if lembrada is not None:
        m = lembrada.memoria
        return TesteOut(intencao="responder", resposta=m.resposta, origem="memoria", fontes=m.fontes,
                        faq_id=m.faq_id, documento_ids=m.documento_ids, modelo=m.modelo, memoria_id=m.id,
                        similaridade_memoria=lembrada.similaridade, trechos=trechos_out)
    faqs = sessao.scalars(select(Faq).where(Faq.ativo.is_(True)).order_by(Faq.id)).all()
    resposta = ia.responder(ContextoIA(
        mensagem=corpo.pergunta,
        faqs=[FaqContexto(f.id, f.pergunta, f.resposta, f.palavras_chave) for f in faqs],
        **dados_para_ia(negocio.carregar(sessao)),
        orientacoes=orientacoes.instrucoes(regras),
        trechos=[
            TrechoContexto(t.id, t.documento, t.texto, t.cobertura, t.termos_encontrados, t.documento_id)
            for t in trechos
        ],
    ))
    texto = resposta.texto or {
        Intencao.SAUDACAO: "(cumprimento: o bot mostra o menu de opções)",
        Intencao.AGENDAR: "(pedido de horário: a assistente mostra os horários livres da agenda)",
        Intencao.HUMANO: "(pedido de atendente: a conversa vai para a fila)",
        Intencao.NAO_SEI: "(a IA não sabe: pede para reformular e, na 2ª vez, chama um consultor)",
    }.get(resposta.intencao, "")
    rota = getattr(ia, "ultima_rota", None)
    return TesteOut(
        intencao=resposta.intencao,
        resposta=texto,
        origem=resposta.origem,
        fontes=list(resposta.fontes),
        faq_id=resposta.faq_id,
        documento_ids=list(resposta.documento_ids),
        modelo=resposta.modelo,
        rota=("simples" if rota.simples else "difícil") if rota else None,
        orientacoes_seguidas=[o.titulo for o in regras] if resposta.origem == "groq" else [],
        trechos=trechos_out,
    )


@rotas.post("/avaliar", status_code=201)
def avaliar_teste(corpo: AvaliarTesteIn, sessao: SessaoDep, relogio: RelogioDep):
    """Certo/errado numa resposta da tela de teste. Certa (ou corrigida) vira memória."""
    if corpo.avaliacao == "ERRADA" and not (corpo.correcao and corpo.correcao.strip()):
        sessao.add(PerguntaPendente(texto=corpo.pergunta, telefone="teste", motivo="RESPOSTA_ERRADA",
                                    resposta_errada=corpo.resposta, criado_em=relogio()))
        sessao.commit()
        return {"resultado": "pendencia"}
    certa = corpo.avaliacao == "CERTA"
    try:
        nova = memoria.aprovar(
            sessao, relogio, pergunta=corpo.pergunta, resposta=corpo.resposta if certa else corpo.correcao,
            origem="aprovada" if certa else "corrigida", fontes=corpo.fontes if certa else [],
            faq_id=corpo.faq_id if certa else None, documento_ids=corpo.documento_ids if certa else [],
            modelo=corpo.modelo, aprovada_por="Base de conhecimento",
        )
    except ValueError as erro:
        raise HTTPException(422, str(erro)) from erro
    sessao.commit()
    return {"resultado": "memoria", "memoriaId": nova.id}


@rotas.get("/pendentes", response_model=list[PerguntaPendenteOut])
def perguntas_pendentes(sessao: SessaoDep):
    """Pendências com a sugestão de conteúdo: a resposta que a equipe deu ao paciente depois que a IA não soube."""
    lista = []
    for pendente in sessao.scalars(
        select(PerguntaPendente).where(PerguntaPendente.resolvida.is_(False)).order_by(PerguntaPendente.id.desc())
    ):
        item = PerguntaPendenteOut.model_validate(pendente)
        achada = copiloto.resposta_da_equipe(sessao, pendente)
        if achada:
            item.sugestao, item.sugestao_autor = achada
        lista.append(item)
    return lista


@rotas.post("/pendentes/{pendente_id}/ensinar", status_code=201)
def ensinar(pendente_id: int, corpo: EnsinarIn, sessao: SessaoDep, relogio: RelogioDep):
    """Escreve a resposta certa para uma pendência: ela vira memória e a pendência sai da lista."""
    pendente = sessao.get(PerguntaPendente, pendente_id)
    if pendente is None:
        raise HTTPException(404, "Pergunta não encontrada.")
    try:
        nova = memoria.aprovar(sessao, relogio, pergunta=corpo.pergunta or pendente.texto, resposta=corpo.resposta,
                               origem="corrigida", aprovada_por="Base de conhecimento")
    except ValueError as erro:
        raise HTTPException(422, str(erro)) from erro
    pendente.resolvida = True
    sessao.commit()
    return {"memoriaId": nova.id}


@rotas.get("/memoria", response_model=list[MemoriaOut])
def listar_memoria(sessao: SessaoDep):
    return sessao.scalars(
        select(MemoriaResposta).order_by(MemoriaResposta.ativa.desc(), MemoriaResposta.usos.desc(),
                                         MemoriaResposta.id.desc())
    ).all()


@rotas.patch("/memoria/{memoria_id}", response_model=MemoriaOut)
def atualizar_memoria(memoria_id: int, corpo: MemoriaAtualizacao, sessao: SessaoDep):
    lembrada = sessao.get(MemoriaResposta, memoria_id)
    if lembrada is None:
        raise HTTPException(404, "Memória não encontrada.")
    if corpo.resposta is not None:
        lembrada.resposta = corpo.resposta.strip()
        lembrada.origem = "corrigida"
    if corpo.ativa is not None:
        lembrada.ativa = corpo.ativa
        lembrada.motivo_inativa = None if corpo.ativa else "Desativada na base de conhecimento"
    sessao.commit()
    return lembrada


@rotas.delete("/memoria/{memoria_id}", status_code=204)
def remover_memoria(memoria_id: int, sessao: SessaoDep):
    lembrada = sessao.get(MemoriaResposta, memoria_id)
    if lembrada is None:
        raise HTTPException(404, "Memória não encontrada.")
    sessao.delete(lembrada)
    sessao.commit()


@rotas.post("/pendentes/{pendente_id}/resolver", status_code=204)
def resolver_pendente(pendente_id: int, sessao: SessaoDep):
    """Marca como resolvida (depois de ensinar a resposta, ou para descartar)."""
    pendente = sessao.get(PerguntaPendente, pendente_id)
    if pendente is None:
        raise HTTPException(404, "Pergunta não encontrada.")
    pendente.resolvida = True
    sessao.commit()
