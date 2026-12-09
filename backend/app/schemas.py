from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel


class Esquema(BaseModel):
    """Base com JSON em camelCase para o frontend e leitura direta dos modelos ORM."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class Opcao(Esquema):
    id: str
    titulo: str
    descricao: str | None = None


class MensagemOut(Esquema):
    id: int
    conversa_id: int
    autor: str
    nome_autor: str | None
    tipo: str
    texto: str
    opcoes: list[Opcao] | None
    origem_resposta: str | None
    fontes: list[str] | None = None
    modelo: str | None = None
    memoria_id: int | None = None
    avaliacao: str | None = None
    criado_em: datetime


class LeadOut(Esquema):
    id: int
    telefone: str
    nome: str | None
    interesse: str | None
    status: str
    observacao: str | None
    criado_em: datetime
    atualizado_em: datetime


class FilaResumo(Esquema):
    id: int
    nome: str
    cor: str


class AtendenteResumo(Esquema):
    id: int
    nome: str
    status: str


class EtiquetaOut(Esquema):
    id: int
    nome: str
    cor: str


class ConversaResumo(Esquema):
    id: int
    telefone: str
    estado: str
    fila: FilaResumo | None
    atendente: AtendenteResumo | None
    etiquetas: list[EtiquetaOut] = []
    atribuida_em: datetime | None = None
    motivo_fila: str | None
    entrou_fila_em: datetime | None
    nao_lidas: int
    ultima_mensagem_em: datetime | None
    posicao_fila: int | None = None
    ultima_mensagem: str | None = None
    lead: LeadOut


class EventoOut(Esquema):
    id: int
    de: str
    para: str
    motivo: str
    atendente: str | None
    para_atendente: str | None = None
    fila: str | None = None
    detalhe: str | None = None
    criado_em: datetime


class ConversaDetalhe(ConversaResumo):
    mensagens: list[MensagemOut]
    eventos: list[EventoOut]


class MensagemClienteIn(Esquema):
    telefone: str = Field(pattern=r"^\d{10,15}$", examples=["5511988887777"])
    nome: str | None = Field(default=None, max_length=120)
    texto: str | None = Field(default=None, max_length=2000)
    opcao_id: str | None = Field(default=None, max_length=60)

    @model_validator(mode="after")
    def texto_ou_opcao(self):
        if not (self.texto and self.texto.strip()) and not self.opcao_id:
            raise ValueError("Mande 'texto' ou 'opcaoId'.")
        return self


class MensagemAtendenteIn(Esquema):
    texto: str = Field(min_length=1, max_length=2000)


class TransferenciaIn(Esquema):
    fila_id: int | None = None
    atendente_id: int | None = None
    nota: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def destino(self):
        if bool(self.fila_id) == bool(self.atendente_id):
            raise ValueError("Escolha uma fila ou uma pessoa.")
        return self


class EncerrarIn(Esquema):
    motivo: str = Field(min_length=2, max_length=60)
    observacao: str | None = Field(default=None, max_length=500)


class EtiquetasConversaIn(Esquema):
    etiqueta_ids: list[int] = Field(max_length=20)


class EntrarIn(Esquema):
    email: str = Field(min_length=3, max_length=120)
    senha: str = Field(min_length=1, max_length=200)


class AtendenteOut(Esquema):
    id: int
    nome: str
    email: str
    papel: str
    status: str
    limite_conversas: int
    ativo: bool
    filas: list[FilaResumo]
    carga: int = 0


class SessaoOut(Esquema):
    token: str
    atendente: AtendenteOut


class AtendenteIn(Esquema):
    nome: str = Field(min_length=2, max_length=60)
    email: str = Field(min_length=3, max_length=120)
    papel: Literal["GESTOR", "ATENDENTE"] = "ATENDENTE"
    limite_conversas: int = Field(5, ge=1, le=30)
    filas: list[int] = []
    senha: str | None = Field(default=None, max_length=200)
    ativo: bool | None = None


class StatusIn(Esquema):
    status: Literal["ONLINE", "PAUSA", "OFFLINE"]


class FilaIn(Esquema):
    nome: str = Field(min_length=2, max_length=60)
    descricao: str | None = Field(default=None, max_length=200)
    cor: str = "azul"
    interesses: list[str] = []
    padrao: bool = False
    ativa: bool | None = None


class FilaOut(Esquema):
    id: int
    nome: str
    descricao: str | None
    cor: str
    ordem: int
    interesses: list[str]
    padrao: bool
    ativa: bool
    aguardando: int = 0
    em_atendimento: int = 0
    online: int = 0
    espera_mais_antiga: datetime | None = None


class EtiquetaIn(Esquema):
    nome: str = Field(min_length=1, max_length=40)
    cor: str = "cinza"


class RespostaRapidaIn(Esquema):
    atalho: str = Field(min_length=1, max_length=30)
    titulo: str = Field(min_length=1, max_length=80)
    texto: str = Field(min_length=1, max_length=2000)


class RespostaRapidaOut(RespostaRapidaIn):
    id: int


class LeadAtualizacao(Esquema):
    nome: str | None = Field(default=None, max_length=120)
    interesse: str | None = None
    status: str | None = None
    observacao: str | None = Field(default=None, max_length=2000)


class FaqIn(Esquema):
    pergunta: str = Field(min_length=3, max_length=200)
    resposta: str = Field(min_length=3, max_length=2000)
    palavras_chave: list[str] = Field(default_factory=list, max_length=30)
    ativo: bool = True


class FaqOut(FaqIn):
    id: int


class DocumentoIn(Esquema):
    titulo: str = Field(min_length=3, max_length=150)
    conteudo: str = Field(min_length=20, max_length=200_000)
    ativo: bool = True


class DocumentoAtualizacao(Esquema):
    titulo: str | None = Field(default=None, min_length=3, max_length=150)
    conteudo: str | None = Field(default=None, min_length=20, max_length=200_000)
    ativo: bool | None = None


class TrechoOut(Esquema):
    id: int
    ordem: int
    texto: str


class DocumentoResumo(Esquema):
    id: int
    titulo: str
    nome_arquivo: str | None
    ativo: bool
    criado_em: datetime
    caracteres: int
    total_trechos: int


class DocumentoDetalhe(DocumentoResumo):
    conteudo: str
    trechos: list[TrechoOut]


class TesteIn(Esquema):
    pergunta: str = Field(min_length=2, max_length=500)
    incluir_rascunhos: bool = False  # testar orientações ainda não publicadas


class TrechoEncontradoOut(Esquema):
    id: int
    documento: str
    texto: str
    relevancia: float
    cobertura: float


class TesteOut(Esquema):
    intencao: str
    resposta: str
    origem: str
    fontes: list[str]
    faq_id: int | None = None
    documento_ids: list[int] = []
    modelo: str | None = None
    memoria_id: int | None = None
    similaridade_memoria: float | None = None
    rota: str | None = None
    orientacao: str | None = None  # orientação que encaminhou para uma fila
    fila: str | None = None
    orientacoes_seguidas: list[str] = []  # instruções que foram no prompt
    trechos: list[TrechoEncontradoOut]


class PerguntaPendenteOut(Esquema):
    id: int
    texto: str
    telefone: str
    motivo: str
    resposta_errada: str | None
    criado_em: datetime
    sugestao: str | None = None  # o que a equipe respondeu ao paciente (sugestão de conteúdo)
    sugestao_autor: str | None = None


class AvaliacaoIn(Esquema):
    avaliacao: Literal["CERTA", "ERRADA"]
    correcao: str | None = Field(default=None, max_length=2000)


class EnsinarIn(Esquema):
    resposta: str = Field(min_length=3, max_length=2000)
    pergunta: str | None = Field(default=None, min_length=2, max_length=500)


class AvaliarTesteIn(Esquema):
    pergunta: str = Field(min_length=2, max_length=500)
    resposta: str = Field(min_length=1, max_length=2000)
    avaliacao: Literal["CERTA", "ERRADA"]
    correcao: str | None = Field(default=None, max_length=2000)
    fontes: list[str] = Field(default_factory=list)
    faq_id: int | None = None
    documento_ids: list[int] = Field(default_factory=list)
    modelo: str | None = None


class MemoriaOut(Esquema):
    id: int
    pergunta: str
    resposta: str
    fontes: list[str]
    origem: str
    modelo: str | None
    aprovada_por: str | None
    usos: int
    ativa: bool
    motivo_inativa: str | None
    criado_em: datetime
    usada_em: datetime | None


class MemoriaAtualizacao(Esquema):
    resposta: str | None = Field(default=None, min_length=3, max_length=2000)
    ativa: bool | None = None


class InteresseNegocio(Esquema):
    codigo: str | None = None
    rotulo: str = Field(max_length=24)
    palavras: list[str] = []


class NegocioIn(Esquema):
    nome: str = Field(max_length=80)
    segmento: str = Field(max_length=80)
    tom_de_voz: str = Field(max_length=400)
    cargo_atendente: str = Field(max_length=40)
    emoji: str = Field("", max_length=8)
    apresentacao: str = Field(max_length=200)
    pergunta_menu: str = Field(max_length=100)
    resposta_interesse: str = Field(max_length=400)
    expediente: dict[str, list[str]]  # {"0": ["09:00", "18:00"]}, 0 = segunda
    agendamento_online: bool = False
    interesses: list[InteresseNegocio]


class NegocioOut(NegocioIn):
    modelo: str
    editado: bool = False
    descricao_horario: str
    interesses: list[InteresseNegocio]


class ModeloNegocioOut(Esquema):
    codigo: str
    titulo: str
    descricao: str
    nome: str
    emoji: str
    atual: bool


class OrientacaoIn(Esquema):
    titulo: str = Field(min_length=3, max_length=100)
    instrucao: str = Field(min_length=5, max_length=1000)
    gatilhos: list[str] = Field(default_factory=list, max_length=40)
    fila_id: int | None = None
    ativa: bool = False


class OrientacaoOut(Esquema):
    id: int
    titulo: str
    instrucao: str
    gatilhos: list[str]
    fila: FilaResumo | None
    ativa: bool
    usos: int
    atualizado_em: datetime


class AgendamentoOut(Esquema):
    id: int
    inicio: datetime
    servico: str
    status: str
    criado_por: str
    criado_em: datetime
    conversa_id: int | None
    lead: LeadOut


class AgendarIn(Esquema):
    conversa_id: int
    inicio: datetime
    servico: str | None = Field(default=None, max_length=60)


class StatusAgendamentoIn(Esquema):
    status: Literal["AGENDADO", "CANCELADO", "COMPARECEU", "FALTOU"]
