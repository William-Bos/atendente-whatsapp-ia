"""Configurações do negócio e modelos prontos (móveis, clínica, imobiliária)."""

from fastapi import APIRouter, HTTPException

from app.dependencias import ConfigDep, GestorDep, RelogioDep, SessaoDep
from app.dominio.modelos_negocio import MODELOS
from app.popular_demo import gerar_conversas
from app.schemas import ModeloNegocioOut, NegocioIn, NegocioOut
from app.servicos import negocio
from app.tempo_real import central

rotas = APIRouter(prefix="/api/negocio", tags=["configurações"])


def _saida(sessao) -> NegocioOut:
    dados = negocio.dados_atuais(sessao)
    perfil = negocio.carregar(sessao)
    return NegocioOut.model_validate({**dados, "descricao_horario": perfil.descricao_horario})


@rotas.get("", response_model=NegocioOut)
def obter(sessao: SessaoDep):
    return _saida(sessao)


@rotas.put("", response_model=NegocioOut)
def salvar(corpo: NegocioIn, sessao: SessaoDep, _: GestorDep):
    try:
        negocio.salvar(sessao, corpo.model_dump())
    except negocio.ConfiguracaoInvalida as erro:
        raise HTTPException(422, str(erro)) from erro
    sessao.commit()
    central.publicar({"tipo": "config"})
    return _saida(sessao)


@rotas.get("/modelos", response_model=list[ModeloNegocioOut])
def listar_modelos(sessao: SessaoDep):
    atual = negocio.dados_atuais(sessao)["modelo"]
    return [
        ModeloNegocioOut(codigo=m.codigo, titulo=m.titulo, descricao=m.descricao, nome=m.perfil["nome"],
                         emoji=m.perfil["emoji"], atual=m.codigo == atual)
        for m in MODELOS.values()
    ]


@rotas.post("/modelos/{codigo}/aplicar", response_model=NegocioOut)
def aplicar_modelo(codigo: str, sessao: SessaoDep, cfg: ConfigDep, relogio: RelogioDep, _: GestorDep,
                   exemplos: bool = True):
    """Troca o negócio inteiro pelo modelo. Apaga conversas, leads, equipe e a base de conhecimento atual
    (todo mundo precisa entrar de novo, com a senha inicial)."""
    if codigo not in MODELOS:
        raise HTTPException(404, "Modelo não encontrado.")
    negocio.aplicar_modelo(sessao, codigo)
    sessao.commit()
    if exemplos:
        gerar_conversas(sessao, cfg, relogio())
    central.publicar({"tipo": "config"})
    return _saida(sessao)
