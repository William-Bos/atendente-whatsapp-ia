export type Estado = 'BOT' | 'FILA' | 'HUMANO' | 'ENCERRADA'
export type StatusLead = 'NOVO' | 'EM_ATENDIMENTO' | 'CONVERTIDO' | 'PERDIDO'
export type Autor = 'CLIENTE' | 'BOT' | 'ATENDENTE' | 'SISTEMA'

export type Opcao = { id: string; titulo: string; descricao?: string | null }

export type Mensagem = {
  id: number
  conversaId: number
  autor: Autor
  nomeAutor: string | null
  tipo: 'texto' | 'botoes' | 'lista'
  texto: string
  opcoes: Opcao[] | null
  origemResposta: 'groq' | 'simulado' | 'regra' | 'memoria' | null
  fontes: string[] | null
  modelo: string | null
  memoriaId: number | null
  avaliacao: 'CERTA' | 'ERRADA' | null
  criadoEm: string
}

export type Lead = {
  id: number
  telefone: string
  nome: string | null
  interesse: string | null
  status: StatusLead
  observacao: string | null
  criadoEm: string
  atualizadoEm: string
}

export type ConversaResumo = {
  id: number
  telefone: string
  estado: Estado
  atendente: string | null
  motivoFila: string | null
  entrouFilaEm: string | null
  naoLidas: number
  ultimaMensagemEm: string | null
  posicaoFila: number | null
  ultimaMensagem: string | null
  lead: Lead
}

export type Evento = {
  id: number
  de: Estado
  para: Estado
  motivo: string
  atendente: string | null
  criadoEm: string
}

export type ConversaDetalhe = ConversaResumo & { mensagens: Mensagem[]; eventos: Evento[] }

export type Faq = { id: number; pergunta: string; resposta: string; palavrasChave: string[]; ativo: boolean }

export type ClienteExemplo = { nome: string; telefone: string; roteiro: string; sugestoes: string[] }

export type Config = {
  nomeLoja: string
  segmento: string
  emoji: string
  modeloNegocio: string
  cargoAtendente: string
  clientesExemplo: ClienteExemplo[]
  exemplosTeste: string[]
  provedorIa: 'groq' | 'simulado'
  modeloIa: string | null
  modeloSimples: string | null
  modelosProva: string[]
  atendentes: string[]
  interesses: Record<string, string>
  statusLead: StatusLead[]
  horarioAtendimento: string
}

export type InteresseNegocio = { codigo?: string | null; rotulo: string; palavras: string[] }

export type Negocio = {
  nome: string
  segmento: string
  tomDeVoz: string
  cargoAtendente: string
  emoji: string
  apresentacao: string
  perguntaMenu: string
  respostaInteresse: string
  expediente: Record<string, [string, string]>
  atendentes: string[]
  interesses: InteresseNegocio[]
}

export type NegocioSalvo = Negocio & { modelo: string; editado: boolean; descricaoHorario: string }

export type ModeloNegocio = { codigo: string; titulo: string; descricao: string; nome: string; emoji: string; atual: boolean }

export type Metricas = {
  totalLeads: number
  leadsHoje: number
  taxaConversao: number
  leadsPorStatus: Record<StatusLead, number>
  leadsPorInteresse: { interesse: string; rotulo: string; leads: number }[]
  leadsPorDia: { dia: string; leads: number }[]
  totalConversas: number
  resolvidasPelaIa: number
  taxaResolucaoIa: number
  transferenciasPorMotivo: Record<string, number>
  tempoMedioEsperaSegundos: number | null
  naFilaAgora: number
  emAtendimentoAgora: number
  respostasPorOrigem: Record<string, number>
}

export type DocumentoResumo = {
  id: number
  titulo: string
  nomeArquivo: string | null
  ativo: boolean
  criadoEm: string
  caracteres: number
  totalTrechos: number
}
export type DocumentoDetalhe = DocumentoResumo & { conteudo: string; trechos: { id: number; ordem: number; texto: string }[] }

export type TrechoEncontrado = { id: number; documento: string; texto: string; relevancia: number; cobertura: number }

export type ResultadoTeste = {
  intencao: string
  resposta: string
  origem: string
  fontes: string[]
  faqId: number | null
  documentoIds: number[]
  modelo: string | null
  memoriaId: number | null
  similaridadeMemoria: number | null
  rota: string | null
  trechos: TrechoEncontrado[]
}

export type Pendente = {
  id: number
  texto: string
  telefone: string
  motivo: 'SEM_RESPOSTA' | 'RESPOSTA_ERRADA'
  respostaErrada: string | null
  criadoEm: string
}

export type Memoria = {
  id: number
  pergunta: string
  resposta: string
  fontes: string[]
  origem: 'aprovada' | 'corrigida'
  modelo: string | null
  aprovadaPor: string | null
  usos: number
  ativa: boolean
  motivoInativa: string | null
  criadoEm: string
  usadaEm: string | null
}

export type ResultadoModelo = {
  modelo: string
  acertos: number
  total: number
  taxaAcerto: number
  tempoMedioMs: number | null
  tokensMedios: number | null
  respostas: { memoriaId: number; resposta: string; nota: number; acertou: boolean; erro: string | null }[]
}

export type RodadaProva = {
  id: number
  criadoEm: string
  perguntas: { memoriaId: number; pergunta: string; esperada: string }[]
  modelos: ResultadoModelo[]
  notaParaAcerto: number
}

async function requisicao<T>(caminho: string, init?: RequestInit): Promise<T> {
  const resposta = await fetch(caminho, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  if (!resposta.ok) {
    let detalhe = `Erro ${resposta.status}`
    try {
      const corpo = await resposta.json()
      if (typeof corpo.detail === 'string') detalhe = corpo.detail
      else if (Array.isArray(corpo.detail)) detalhe = corpo.detail.map((d: { msg: string }) => d.msg).join('; ')
    } catch {
      /* resposta sem JSON */
    }
    throw new Error(detalhe)
  }
  if (resposta.status === 204) return undefined as T
  return resposta.json() as Promise<T>
}

const json = (corpo: unknown) => JSON.stringify(corpo)

export const api = {
  config: () => requisicao<Config>('/api/config'),

  // Configurações do negócio
  negocio: () => requisicao<NegocioSalvo>('/api/negocio'),
  salvarNegocio: (dados: Negocio) => requisicao<NegocioSalvo>('/api/negocio', { method: 'PUT', body: json(dados) }),
  modelosNegocio: () => requisicao<ModeloNegocio[]>('/api/negocio/modelos'),
  aplicarModelo: (codigo: string, exemplos: boolean) =>
    requisicao<NegocioSalvo>(`/api/negocio/modelos/${codigo}/aplicar?exemplos=${exemplos}`, { method: 'POST' }),

  // Simulador
  enviarComoCliente: (corpo: { telefone: string; nome?: string; texto?: string; opcaoId?: string }) =>
    requisicao<Mensagem[]>('/api/simulador/mensagens', { method: 'POST', body: json(corpo) }),
  conversaDoTelefone: (telefone: string) =>
    requisicao<ConversaDetalhe | null>(`/api/simulador/conversas/${telefone}`),
  recomecar: (telefone: string) => requisicao<void>(`/api/simulador/conversas/${telefone}`, { method: 'DELETE' }),

  // Painel de atendimento
  conversas: () => requisicao<ConversaResumo[]>('/api/conversas'),
  conversa: (id: number) => requisicao<ConversaDetalhe>(`/api/conversas/${id}`),
  assumir: (id: number, atendente: string) =>
    requisicao<ConversaResumo>(`/api/conversas/${id}/assumir`, { method: 'POST', body: json({ atendente }) }),
  assumirProxima: (atendente: string) =>
    requisicao<ConversaResumo>('/api/conversas/proxima/assumir', { method: 'POST', body: json({ atendente }) }),
  responder: (id: number, atendente: string, texto: string) =>
    requisicao<Mensagem>(`/api/conversas/${id}/mensagens`, { method: 'POST', body: json({ atendente, texto }) }),
  devolver: (id: number, atendente: string) =>
    requisicao<ConversaResumo>(`/api/conversas/${id}/devolver`, { method: 'POST', body: json({ atendente }) }),
  encerrar: (id: number, atendente: string) =>
    requisicao<ConversaResumo>(`/api/conversas/${id}/encerrar`, { method: 'POST', body: json({ atendente }) }),
  marcarLida: (id: number) => requisicao<ConversaResumo>(`/api/conversas/${id}/lida`, { method: 'POST' }),
  avaliarMensagem: (conversaId: number, mensagemId: number, corpo: { avaliacao: 'CERTA' | 'ERRADA'; atendente: string; correcao?: string }) =>
    requisicao<Mensagem>(`/api/conversas/${conversaId}/mensagens/${mensagemId}/avaliar`, { method: 'POST', body: json(corpo) }),

  // Leads e métricas
  leads: () => requisicao<Lead[]>('/api/leads'),
  atualizarLead: (id: number, dados: Partial<Pick<Lead, 'nome' | 'interesse' | 'status' | 'observacao'>>) =>
    requisicao<Lead>(`/api/leads/${id}`, { method: 'PATCH', body: json(dados) }),
  metricas: () => requisicao<Metricas>('/api/metricas'),

  // Base de conhecimento
  faqs: () => requisicao<Faq[]>('/api/faqs'),
  criarFaq: (faq: Omit<Faq, 'id'>) => requisicao<Faq>('/api/faqs', { method: 'POST', body: json(faq) }),
  salvarFaq: (faq: Faq) => requisicao<Faq>(`/api/faqs/${faq.id}`, { method: 'PUT', body: json(faq) }),
  removerFaq: (id: number) => requisicao<void>(`/api/faqs/${id}`, { method: 'DELETE' }),

  // Documentos, teste, pendências e memória
  documentos: () => requisicao<DocumentoResumo[]>('/api/treinamento/documentos'),
  documento: (id: number) => requisicao<DocumentoDetalhe>(`/api/treinamento/documentos/${id}`),
  criarDocumento: (corpo: { titulo: string; conteudo: string }) =>
    requisicao<DocumentoDetalhe>('/api/treinamento/documentos', { method: 'POST', body: json(corpo) }),
  enviarArquivo: async (arquivo: File, titulo?: string) => {
    const dados = new FormData()
    dados.append('arquivo', arquivo)
    if (titulo) dados.append('titulo', titulo)
    const r = await fetch('/api/treinamento/documentos/arquivo', { method: 'POST', body: dados })
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? `Erro ${r.status}`)
    return (await r.json()) as DocumentoDetalhe
  },
  atualizarDocumento: (id: number, corpo: Partial<{ titulo: string; conteudo: string; ativo: boolean }>) =>
    requisicao<DocumentoDetalhe>(`/api/treinamento/documentos/${id}`, { method: 'PATCH', body: json(corpo) }),
  removerDocumento: (id: number) => requisicao<void>(`/api/treinamento/documentos/${id}`, { method: 'DELETE' }),
  testar: (pergunta: string) =>
    requisicao<ResultadoTeste>('/api/treinamento/testar', { method: 'POST', body: json({ pergunta }) }),
  avaliarTeste: (corpo: {
    pergunta: string
    resposta: string
    avaliacao: 'CERTA' | 'ERRADA'
    correcao?: string
    fontes: string[]
    faqId: number | null
    documentoIds: number[]
    modelo: string | null
  }) => requisicao<{ resultado: string }>('/api/treinamento/avaliar', { method: 'POST', body: json(corpo) }),
  pendentes: () => requisicao<Pendente[]>('/api/treinamento/pendentes'),
  ensinar: (id: number, resposta: string) =>
    requisicao<{ memoriaId: number }>(`/api/treinamento/pendentes/${id}/ensinar`, { method: 'POST', body: json({ resposta }) }),
  descartarPendente: (id: number) => requisicao<void>(`/api/treinamento/pendentes/${id}/resolver`, { method: 'POST' }),
  memoria: () => requisicao<Memoria[]>('/api/treinamento/memoria'),
  atualizarMemoria: (id: number, corpo: Partial<{ resposta: string; ativa: boolean }>) =>
    requisicao<Memoria>(`/api/treinamento/memoria/${id}`, { method: 'PATCH', body: json(corpo) }),
  removerMemoria: (id: number) => requisicao<void>(`/api/treinamento/memoria/${id}`, { method: 'DELETE' }),

  // Prova de qualidade
  ultimaProva: () => requisicao<RodadaProva | null>('/api/prova/ultima'),
  rodarProva: () => requisicao<RodadaProva>('/api/prova/rodar', { method: 'POST' }),
}
