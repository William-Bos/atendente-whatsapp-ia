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
  origemResposta: 'groq' | 'simulado' | 'regra' | null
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

export type Config = {
  nomeLoja: string
  provedorIa: 'groq' | 'simulado'
  modeloIa: string | null
  atendentes: string[]
  interesses: Record<string, string>
  statusLead: StatusLead[]
  horarioAtendimento: string
}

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
}
