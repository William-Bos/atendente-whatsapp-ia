export type Estado = 'BOT' | 'FILA' | 'HUMANO' | 'ENCERRADA'
export type StatusLead = 'NOVO' | 'EM_ATENDIMENTO' | 'CONVERTIDO' | 'PERDIDO'
export type Autor = 'CLIENTE' | 'BOT' | 'ATENDENTE' | 'SISTEMA' | 'NOTA'
export type StatusAtendente = 'ONLINE' | 'PAUSA' | 'OFFLINE'
export type Papel = 'GESTOR' | 'ATENDENTE'
export type Cor = 'azul' | 'verde' | 'ambar' | 'vermelho' | 'roxo' | 'rosa' | 'ciano' | 'cinza'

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

export type FilaResumo = { id: number; nome: string; cor: Cor }
export type AtendenteResumo = { id: number; nome: string; status: StatusAtendente }
export type Etiqueta = { id: number; nome: string; cor: Cor }

export type Atendente = {
  id: number
  nome: string
  email: string
  papel: Papel
  status: StatusAtendente
  limiteConversas: number
  ativo: boolean
  filas: FilaResumo[]
  carga: number
}

export type Fila = {
  id: number
  nome: string
  descricao: string | null
  cor: Cor
  ordem: number
  interesses: string[]
  padrao: boolean
  ativa: boolean
  aguardando: number
  emAtendimento: number
  online: number
  esperaMaisAntiga: string | null
}

export type RespostaRapida = { id: number; atalho: string; titulo: string; texto: string }

export type Caixa = 'minhas' | 'fila' | 'ia' | 'todas' | 'encerradas'
export type FiltroConversas = { caixa: Caixa; filaId?: number; etiquetaId?: number; atendenteId?: number; busca?: string }

export type ConversaResumo = {
  id: number
  telefone: string
  estado: Estado
  fila: FilaResumo | null
  atendente: AtendenteResumo | null
  etiquetas: Etiqueta[]
  atribuidaEm: string | null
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
  paraAtendente: string | null
  fila: string | null
  detalhe: string | null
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
  motivosEncerramento: string[]
  interesses: Record<string, string>
  statusLead: StatusLead[]
  horarioAtendimento: string
  agendamentoOnline: boolean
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
  interesses: InteresseNegocio[]
  agendamentoOnline: boolean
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
  orientacao: string | null
  fila: string | null
  orientacoesSeguidas: string[]
  trechos: TrechoEncontrado[]
}

export type Orientacao = {
  id: number
  titulo: string
  instrucao: string
  gatilhos: string[]
  fila: FilaResumo | null
  ativa: boolean
  usos: number
  atualizadoEm: string
}
export type OrientacaoIn = { titulo: string; instrucao: string; gatilhos: string[]; filaId: number | null; ativa: boolean }

export type StatusAgendamento = 'AGENDADO' | 'CANCELADO' | 'COMPARECEU' | 'FALTOU'
export type Agendamento = {
  id: number
  inicio: string
  servico: string
  status: StatusAgendamento
  criadoPor: string
  criadoEm: string
  conversaId: number | null
  lead: Lead
}
export type HorarioLivre = { inicio: string; rotulo: string }

export type Pendente = {
  id: number
  texto: string
  telefone: string
  motivo: 'SEM_RESPOSTA' | 'RESPOSTA_ERRADA'
  respostaErrada: string | null
  criadoEm: string
  sugestao: string | null
  sugestaoAutor: string | null
}

export type SugestaoCopiloto = { texto: string | null; fontes: string[]; origem: string | null; pergunta: string | null; aviso?: string }
export type ResumoConversa = { texto: string; origem: 'groq' | 'regras' }

export type DesempenhoIa = {
  dias: number
  conversas: number
  resolvidasPelaIa: number
  taxaResolucao: number
  passaramParaEquipe: { pacientePediu: number; iaNaoSoube: number; orientacao: number }
  respostasIa: number
  respostasDaMemoria: number
  avaliacoes: { certas: number; erradas: number; taxaAcerto: number | null }
  consultasPelaIa: number
  consultasTotal: number
  conteudosMaisUsados: { fonte: string; usos: number }[]
  orientacoes: { titulo: string; usos: number; fila: string | null }[]
  semResposta: number
  comSugestao: number
  porDia: { dia: string; resolvidas: number; comEquipe: number }[]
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

const CHAVE_TOKEN = 'painel-token'
export const sessao = {
  token: () => localStorage.getItem(CHAVE_TOKEN),
  guardar: (token: string) => localStorage.setItem(CHAVE_TOKEN, token),
  limpar: () => {
    localStorage.removeItem(CHAVE_TOKEN)
    window.dispatchEvent(new Event('sessao-encerrada'))
  },
}

function cabecalhoLogin(): Record<string, string> {
  const token = sessao.token()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

async function requisicao<T>(caminho: string, init?: RequestInit): Promise<T> {
  const resposta = await fetch(caminho, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...cabecalhoLogin(), ...init?.headers },
  })
  if (resposta.status === 401 && !caminho.startsWith('/api/auth/entrar')) sessao.limpar()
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

function consulta(filtro: FiltroConversas) {
  const p = new URLSearchParams({ caixa: filtro.caixa })
  if (filtro.filaId) p.set('fila_id', String(filtro.filaId))
  if (filtro.etiquetaId) p.set('etiqueta_id', String(filtro.etiquetaId))
  if (filtro.atendenteId) p.set('atendente_id', String(filtro.atendenteId))
  if (filtro.busca?.trim()) p.set('busca', filtro.busca.trim())
  return p.toString()
}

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

  // Login
  entrar: (email: string, senha: string) =>
    requisicao<{ token: string; atendente: Atendente }>('/api/auth/entrar', { method: 'POST', body: json({ email, senha }) }),
  eu: () => requisicao<Atendente>('/api/auth/eu'),
  meuStatus: (status: StatusAtendente) =>
    requisicao<Atendente>('/api/auth/eu/status', { method: 'PUT', body: json({ status }) }),
  sair: () => requisicao<void>('/api/auth/sair', { method: 'POST' }),

  // Equipe, filas, etiquetas e respostas rápidas
  equipe: () => requisicao<Atendente[]>('/api/equipe'),
  salvarAtendente: (dados: { id?: number; nome: string; email: string; papel: Papel; limiteConversas: number; filas: number[]; senha?: string; ativo?: boolean }) =>
    requisicao<Atendente>(dados.id ? `/api/equipe/${dados.id}` : '/api/equipe', { method: dados.id ? 'PUT' : 'POST', body: json(dados) }),
  statusAtendente: (id: number, status: StatusAtendente) =>
    requisicao<Atendente>(`/api/equipe/${id}/status`, { method: 'PUT', body: json({ status }) }),
  filas: () => requisicao<Fila[]>('/api/filas'),
  salvarFila: (dados: { id?: number; nome: string; descricao?: string | null; cor: Cor; interesses: string[]; padrao: boolean; ativa?: boolean }) =>
    requisicao<Fila>(dados.id ? `/api/filas/${dados.id}` : '/api/filas', { method: dados.id ? 'PUT' : 'POST', body: json(dados) }),
  removerFila: (id: number) => requisicao<void>(`/api/filas/${id}`, { method: 'DELETE' }),
  etiquetas: () => requisicao<Etiqueta[]>('/api/etiquetas'),
  usoEtiquetas: () => requisicao<Record<string, number>>('/api/etiquetas/uso'),
  salvarEtiqueta: (dados: { id?: number; nome: string; cor: Cor }) =>
    requisicao<Etiqueta>(dados.id ? `/api/etiquetas/${dados.id}` : '/api/etiquetas', { method: dados.id ? 'PUT' : 'POST', body: json(dados) }),
  removerEtiqueta: (id: number) => requisicao<void>(`/api/etiquetas/${id}`, { method: 'DELETE' }),
  respostasRapidas: () => requisicao<RespostaRapida[]>('/api/respostas-rapidas'),
  salvarRespostaRapida: (dados: { id?: number; atalho: string; titulo: string; texto: string }) =>
    requisicao<RespostaRapida>(dados.id ? `/api/respostas-rapidas/${dados.id}` : '/api/respostas-rapidas', {
      method: dados.id ? 'PUT' : 'POST',
      body: json(dados),
    }),
  removerRespostaRapida: (id: number) => requisicao<void>(`/api/respostas-rapidas/${id}`, { method: 'DELETE' }),

  // Painel de atendimento
  conversas: (filtro: FiltroConversas = { caixa: 'todas' }) =>
    requisicao<ConversaResumo[]>(`/api/conversas?${consulta(filtro)}`),
  contagem: () => requisicao<Record<'minhas' | 'fila' | 'ia' | 'todas', number>>('/api/conversas/contagem'),
  conversa: (id: number) => requisicao<ConversaDetalhe>(`/api/conversas/${id}`),
  assumir: (id: number) => requisicao<ConversaResumo>(`/api/conversas/${id}/assumir`, { method: 'POST' }),
  assumirProxima: () => requisicao<ConversaResumo>('/api/conversas/proxima/assumir', { method: 'POST' }),
  responder: (id: number, texto: string) =>
    requisicao<Mensagem>(`/api/conversas/${id}/mensagens`, { method: 'POST', body: json({ texto }) }),
  nota: (id: number, texto: string) =>
    requisicao<Mensagem>(`/api/conversas/${id}/notas`, { method: 'POST', body: json({ texto }) }),
  transferir: (id: number, destino: { filaId?: number; atendenteId?: number; nota?: string }) =>
    requisicao<ConversaResumo>(`/api/conversas/${id}/transferir`, { method: 'POST', body: json(destino) }),
  etiquetarConversa: (id: number, etiquetaIds: number[]) =>
    requisicao<ConversaResumo>(`/api/conversas/${id}/etiquetas`, { method: 'PUT', body: json({ etiquetaIds }) }),
  devolver: (id: number) => requisicao<ConversaResumo>(`/api/conversas/${id}/devolver`, { method: 'POST' }),
  encerrar: (id: number, motivo: string, observacao?: string) =>
    requisicao<ConversaResumo>(`/api/conversas/${id}/encerrar`, { method: 'POST', body: json({ motivo, observacao }) }),
  marcarLida: (id: number) => requisicao<ConversaResumo>(`/api/conversas/${id}/lida`, { method: 'POST' }),
  avaliarMensagem: (conversaId: number, mensagemId: number, corpo: { avaliacao: 'CERTA' | 'ERRADA'; correcao?: string }) =>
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
    const r = await fetch('/api/treinamento/documentos/arquivo', { method: 'POST', body: dados, headers: cabecalhoLogin() })
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail ?? `Erro ${r.status}`)
    return (await r.json()) as DocumentoDetalhe
  },
  atualizarDocumento: (id: number, corpo: Partial<{ titulo: string; conteudo: string; ativo: boolean }>) =>
    requisicao<DocumentoDetalhe>(`/api/treinamento/documentos/${id}`, { method: 'PATCH', body: json(corpo) }),
  removerDocumento: (id: number) => requisicao<void>(`/api/treinamento/documentos/${id}`, { method: 'DELETE' }),
  testar: (pergunta: string) =>
    requisicao<ResultadoTeste>('/api/treinamento/testar', { method: 'POST', body: json({ pergunta }) }),
  testarComRascunhos: (pergunta: string, incluirRascunhos: boolean) =>
    requisicao<ResultadoTeste>('/api/treinamento/testar', { method: 'POST', body: json({ pergunta, incluirRascunhos }) }),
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

  // Orientações da equipe
  orientacoes: () => requisicao<Orientacao[]>('/api/orientacoes'),
  criarOrientacao: (corpo: OrientacaoIn) =>
    requisicao<Orientacao>('/api/orientacoes', { method: 'POST', body: json(corpo) }),
  editarOrientacao: (id: number, corpo: OrientacaoIn) =>
    requisicao<Orientacao>(`/api/orientacoes/${id}`, { method: 'PUT', body: json(corpo) }),
  removerOrientacao: (id: number) => requisicao<void>(`/api/orientacoes/${id}`, { method: 'DELETE' }),

  // Agenda
  agenda: (dias = 7, passados = 0) => requisicao<Agendamento[]>(`/api/agenda?dias=${dias}&passados=${passados}`),
  agendaDoContato: (leadId: number) => requisicao<Agendamento[]>(`/api/agenda?lead_id=${leadId}`),
  horariosLivres: (quantidade = 12) => requisicao<HorarioLivre[]>(`/api/agenda/livres?quantidade=${quantidade}`),
  marcarConsulta: (corpo: { conversaId: number; inicio: string; servico?: string }) =>
    requisicao<Agendamento>('/api/agenda', { method: 'POST', body: json(corpo) }),
  statusConsulta: (id: number, status: StatusAgendamento) =>
    requisicao<Agendamento>(`/api/agenda/${id}`, { method: 'PATCH', body: json({ status }) }),

  // Copiloto e desempenho da IA
  sugerirResposta: (conversaId: number) =>
    requisicao<SugestaoCopiloto>(`/api/conversas/${conversaId}/copiloto/sugestao`, { method: 'POST' }),
  resumoConversa: (conversaId: number) =>
    requisicao<ResumoConversa>(`/api/conversas/${conversaId}/copiloto/resumo`, { method: 'POST' }),
  desempenhoIa: (dias = 7) => requisicao<DesempenhoIa>(`/api/ia/desempenho?dias=${dias}`),

  // Prova de qualidade
  ultimaProva: () => requisicao<RodadaProva | null>('/api/prova/ultima'),
  rodarProva: () => requisicao<RodadaProva>('/api/prova/rodar', { method: 'POST' }),
}
