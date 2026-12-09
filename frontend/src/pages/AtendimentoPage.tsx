import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Caixa, type ConversaDetalhe, type ConversaResumo, type Evento, type Mensagem, type StatusLead } from '../lib/api'
import { useSessao } from '../lib/sessao'
import { useAgora } from '../lib/agora'
import { Avatar, Cartao, ChipCor, ChipFila, EtiquetaEstado } from '../components/Etiquetas'
import { TextoWhatsApp } from '../components/TextoWhatsApp'
import { AvaliacaoResposta } from '../components/AvaliacaoResposta'
import { Botao } from '../components/Modal'
import { IconeBusca, IconeTransferir } from '../components/Icones'
import { Compositor } from '../components/atendimento/Compositor'
import { ModalEncerrar } from '../components/atendimento/ModalEncerrar'
import { ModalTransferir } from '../components/atendimento/ModalTransferir'
import { CartaoConsultas } from '../components/atendimento/CartaoConsultas'
import { CartaoResumo } from '../components/atendimento/CartaoResumo'
import { SeletorEtiquetas } from '../components/atendimento/SeletorEtiquetas'
import { dataHora, duracao, hora, iniciais, ROTULO_MOTIVO, ROTULO_STATUS, telefone } from '../lib/formatar'

const CAIXAS: { id: Caixa; rotulo: string }[] = [
  { id: 'minhas', rotulo: 'Minhas' },
  { id: 'fila', rotulo: 'Fila' },
  { id: 'ia', rotulo: 'IA' },
  { id: 'todas', rotulo: 'Todas' },
  { id: 'encerradas', rotulo: 'Encerradas' },
]

export function AtendimentoPage() {
  const { id } = useParams()
  const selecionada = id ? Number(id) : null
  return (
    // Consulta de contêiner: com o celular de teste aberto ao lado, a ficha do contato some e a conversa não espreme
    <div className="@container">
      <div className="grid h-[calc(100vh-3rem)] min-h-[600px] gap-4 @2xl:grid-cols-[300px_1fr] @5xl:grid-cols-[300px_1fr_280px] @7xl:grid-cols-[340px_1fr_300px]">
        <ListaConversas selecionada={selecionada} />
        {selecionada ? (
          <Chat key={selecionada} id={selecionada} />
        ) : (
          <div className="flex items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white/50 p-8 text-center text-sm text-slate-500">
            <div>
              <p className="mb-1 text-base font-medium text-slate-700">Escolha uma conversa</p>
              <p>Quando você está disponível, as conversas das suas filas chegam sozinhas em “Minhas”.</p>
            </div>
          </div>
        )}
        <div className="hidden min-h-0 @5xl:block">{selecionada && <PainelContato id={selecionada} />}</div>
      </div>
    </div>
  )
}

// ------------------------------------------------------------------ lista

function ListaConversas({ selecionada }: { selecionada: number | null }) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const { usuario } = useSessao()
  const [parametros, setParametros] = useSearchParams()
  const caixa = (parametros.get('caixa') as Caixa) || 'minhas'
  const filaId = Number(parametros.get('fila')) || undefined
  const etiquetaId = Number(parametros.get('etiqueta')) || undefined
  const atendenteId = Number(parametros.get('atendente')) || undefined
  const [busca, setBusca] = useState('')
  const filtro = { caixa, filaId, etiquetaId, atendenteId, busca }

  const conversas = useQuery({ queryKey: ['conversas', filtro], queryFn: () => api.conversas(filtro) })
  const contagem = useQuery({ queryKey: ['contagem'], queryFn: api.contagem })
  const filas = useQuery({ queryKey: ['filas'], queryFn: api.filas })
  const etiquetas = useQuery({ queryKey: ['etiquetas'], queryFn: api.etiquetas })
  const equipe = useQuery({ queryKey: ['equipe'], queryFn: api.equipe })

  const proxima = useMutation({
    mutationFn: api.assumirProxima,
    onSuccess: (c) => {
      queryClient.invalidateQueries({ queryKey: ['conversas'] })
      queryClient.invalidateQueries({ queryKey: ['contagem'] })
      navigate(`/atendimento/${c.id}?caixa=minhas`)
    },
  })

  function mudar(chave: string, valor: string | number | undefined) {
    const novos = new URLSearchParams(parametros)
    if (valor) novos.set(chave, String(valor))
    else novos.delete(chave)
    setParametros(novos, { replace: true })
  }

  const filtrosAtivos = !!(filaId || etiquetaId || atendenteId)

  return (
    <div className="flex min-h-0 flex-col rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="border-b border-slate-100">
        <div className="flex overflow-x-auto px-2 pt-2">
          {CAIXAS.map((c) => {
            const n = c.id === 'encerradas' ? undefined : contagem.data?.[c.id]
            const ativa = c.id === caixa
            return (
              <button
                key={c.id}
                onClick={() => mudar('caixa', c.id === 'minhas' ? undefined : c.id)}
                className={`flex shrink-0 items-center gap-1 border-b-2 px-2 pb-2 text-[13px] whitespace-nowrap ${
                  ativa ? 'border-zap-verde font-semibold text-slate-900' : 'border-transparent text-slate-500 hover:text-slate-700'
                }`}
              >
                {c.rotulo}
                {n !== undefined && (
                  <span
                    className={`rounded-full px-1.5 text-[10px] font-semibold ${
                      c.id === 'fila' && n > 0 ? 'bg-amber-300 text-amber-950' : 'bg-slate-100 text-slate-600'
                    }`}
                  >
                    {n}
                  </span>
                )}
              </button>
            )
          })}
        </div>
      </div>

      <div className="space-y-2 border-b border-slate-100 p-2.5">
        <label className="flex items-center gap-2 rounded-lg bg-slate-100 px-2.5 py-1.5 text-sm">
          <IconeBusca className="h-4 w-4 text-slate-400" />
          <input
            value={busca}
            onChange={(e) => setBusca(e.target.value)}
            placeholder="Buscar por nome ou telefone"
            className="min-w-0 flex-1 bg-transparent outline-none"
          />
        </label>
        <div className="flex gap-1.5">
          <Filtro valor={filaId} onChange={(v) => mudar('fila', v)} vazio="Todas as filas" opcoes={filas.data?.map((f) => [f.id, f.nome])} />
          <Filtro valor={etiquetaId} onChange={(v) => mudar('etiqueta', v)} vazio="Etiquetas" opcoes={etiquetas.data?.map((e) => [e.id, e.nome])} />
          {(caixa === 'todas' || caixa === 'encerradas') && (
            <Filtro valor={atendenteId} onChange={(v) => mudar('atendente', v)} vazio="Pessoa" opcoes={equipe.data?.map((a) => [a.id, a.nome.split(' ')[0]])} />
          )}
        </div>
        {caixa === 'fila' && (
          <button
            onClick={() => proxima.mutate()}
            disabled={!contagem.data?.fila || proxima.isPending}
            className="w-full rounded-lg bg-zap-verde py-2 text-sm font-semibold text-white transition hover:bg-zap-verde-escuro disabled:bg-slate-300"
          >
            {contagem.data?.fila ? 'Atender o próximo da fila' : 'Ninguém esperando nas suas filas'}
          </button>
        )}
        {proxima.isError && <p className="text-xs text-red-600">{proxima.error.message}</p>}
      </div>

      <div className="rolagem-fina min-h-0 flex-1 overflow-y-auto">
        {conversas.data?.map((c) => (
          <ItemConversa key={c.id} conversa={c} ativa={c.id === selecionada} euId={usuario?.id} busca={parametros.toString()} />
        ))}
        {conversas.data?.length === 0 && (
          <p className="px-4 py-8 text-center text-sm text-slate-400">
            {filtrosAtivos || busca
              ? 'Nenhuma conversa com esses filtros.'
              : {
                  minhas: usuario?.status === 'ONLINE' ? 'Nenhuma conversa com você agora.' : 'Fique disponível para receber conversas.',
                  fila: 'Ninguém esperando. 🎉',
                  ia: 'Nenhuma conversa com a IA agora.',
                  todas: 'Nenhuma conversa em andamento.',
                  encerradas: 'Nenhuma conversa encerrada.',
                }[caixa]}
          </p>
        )}
      </div>
    </div>
  )
}

function Filtro({ valor, onChange, vazio, opcoes }: {
  valor?: number
  onChange: (v: number | undefined) => void
  vazio: string
  opcoes?: [number, string][]
}) {
  return (
    <select
      value={valor ?? ''}
      onChange={(e) => onChange(Number(e.target.value) || undefined)}
      className={`min-w-0 flex-1 rounded-md border px-1.5 py-1 text-xs ${valor ? 'border-zap-verde bg-emerald-50 text-emerald-900' : 'border-slate-200 text-slate-600'}`}
    >
      <option value="">{vazio}</option>
      {opcoes?.map(([id, nome]) => (
        <option key={id} value={id}>
          {nome}
        </option>
      ))}
    </select>
  )
}

function ItemConversa({ conversa: c, ativa, euId, busca }: { conversa: ConversaResumo; ativa: boolean; euId?: number; busca: string }) {
  const agora = useAgora()
  const espera = c.entrouFilaEm ? (agora - new Date(c.entrouFilaEm).getTime()) / 1000 : 0
  const nome = c.lead.nome ?? telefone(c.telefone)
  return (
    <Link
      to={`/atendimento/${c.id}${busca ? `?${busca}` : ''}`}
      className={`entrar flex gap-2.5 border-b border-slate-100 px-3 py-2.5 transition ${ativa ? 'bg-emerald-50' : 'hover:bg-slate-50'}`}
    >
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-slate-200 text-xs font-semibold text-slate-600">
        {iniciais(nome)}
      </span>
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <span className="min-w-0 flex-1 truncate font-medium">{nome}</span>
          {c.estado === 'FILA' ? (
            <span className={`text-xs font-semibold ${espera > 300 ? 'text-red-600' : 'text-amber-700'}`}>⏱ {duracao(espera)}</span>
          ) : (
            c.ultimaMensagemEm && <span className="text-[11px] text-slate-400">{hora(c.ultimaMensagemEm)}</span>
          )}
        </div>
        <div className="flex items-center gap-1.5">
          <span className="min-w-0 flex-1 truncate text-xs text-slate-500">{c.ultimaMensagem?.replace(/[*_~]/g, '')}</span>
          {c.naoLidas > 0 && c.estado === 'HUMANO' && (
            <span className="rounded-full bg-zap-claro px-1.5 text-[11px] font-bold text-white">{c.naoLidas}</span>
          )}
        </div>
        <div className="mt-1 flex flex-wrap items-center gap-1">
          {c.estado === 'BOT' && <span className="rounded-md bg-sky-50 px-1.5 py-px text-[10px] font-medium text-sky-700">IA atendendo</span>}
          {c.fila && c.estado !== 'BOT' && <ChipFila fila={c.fila} pequeno />}
          {c.etiquetas.slice(0, 2).map((e) => (
            <ChipCor key={e.id} nome={e.nome} cor={e.cor} pequeno />
          ))}
          {c.etiquetas.length > 2 && <span className="text-[10px] text-slate-400">+{c.etiquetas.length - 2}</span>}
          {c.atendente && (
            <span className="ml-auto flex items-center gap-1 text-[11px] text-slate-500">
              {c.atendente.id === euId ? 'Você' : c.atendente.nome.split(' ')[0]}
              <Avatar id={c.atendente.id} nome={c.atendente.nome} tamanho="sm" />
            </span>
          )}
        </div>
      </div>
    </Link>
  )
}

// ------------------------------------------------------------------ conversa

type Item = { tipo: 'mensagem'; m: Mensagem } | { tipo: 'evento'; e: Evento }

/** Mensagens e eventos (transferências, distribuição) numa linha do tempo só. */
function linhaDoTempo(c: ConversaDetalhe): Item[] {
  const peso = (i: Item) => (i.tipo === 'mensagem' ? (i.m.autor === 'CLIENTE' ? 0 : 2) : 1)
  const itens: Item[] = [
    ...c.mensagens.map((m) => ({ tipo: 'mensagem' as const, m })),
    ...c.eventos.filter((e) => e.motivo !== 'CLIENTE_VOLTOU').map((e) => ({ tipo: 'evento' as const, e })),
  ]
  const quando = (i: Item) => new Date(i.tipo === 'mensagem' ? i.m.criadoEm : i.e.criadoEm).getTime()
  return itens.sort((a, b) => quando(a) - quando(b) || peso(a) - peso(b))
}

function Chat({ id }: { id: number }) {
  const queryClient = useQueryClient()
  const { usuario, gestor } = useSessao()
  const fimRef = useRef<HTMLDivElement>(null)
  const [modal, setModal] = useState<'transferir' | 'encerrar' | null>(null)
  const conversa = useQuery({ queryKey: ['conversa', id], queryFn: () => api.conversa(id) })
  const c = conversa.data

  const aposAcao = () => {
    for (const chave of ['conversa', 'conversas', 'contagem', 'equipe', 'filas']) queryClient.invalidateQueries({ queryKey: [chave] })
  }
  const assumir = useMutation({ mutationFn: () => api.assumir(id), onSuccess: aposAcao })
  const devolver = useMutation({ mutationFn: () => api.devolver(id), onSuccess: aposAcao })
  const marcarLida = useMutation({ mutationFn: () => api.marcarLida(id) })

  const minha = c?.estado === 'HUMANO' && c.atendente?.id === usuario?.id
  const podeTransferir =
    !!c && c.estado !== 'ENCERRADA' && (gestor || minha || c.estado === 'BOT' || (c.estado === 'FILA' && usuario?.filas.some((f) => f.id === c.fila?.id)))
  const erro = [assumir, devolver].find((m) => m.isError)?.error

  useEffect(() => {
    fimRef.current?.scrollIntoView({ block: 'end' })
  }, [c?.mensagens.length, c?.eventos.length])

  useEffect(() => {
    if (minha && c && c.naoLidas > 0 && !marcarLida.isPending) marcarLida.mutate()
  }, [minha, c?.naoLidas]) // eslint-disable-line react-hooks/exhaustive-deps

  if (conversa.isError) return <div className="p-6 text-sm text-red-600">Conversa não encontrada.</div>
  if (!c) return <div className="rounded-xl bg-white p-6 text-sm text-slate-500">Carregando…</div>

  const bloqueio =
    c.estado === 'HUMANO' ? (
      `Esta conversa está com ${c.atendente?.nome}. Use “Nota interna” para deixar um recado.`
    ) : c.estado === 'ENCERRADA' ? (
      'Conversa encerrada. Se o paciente escrever de novo, a assistente virtual atende.'
    ) : (
      <>
        {c.estado === 'FILA' ? 'Esperando na fila.' : 'A assistente virtual está atendendo.'}{' '}
        <button onClick={() => assumir.mutate()} className="font-semibold text-zap-verde hover:underline">
          Assumir para responder
        </button>
      </>
    )

  return (
    <div className="flex min-h-0 flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="space-y-2 border-b border-slate-100 px-4 py-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <div className="min-w-[150px] flex-1">
            <div className="truncate font-semibold">{c.lead.nome ?? 'Paciente sem nome'}</div>
            <div className="flex items-center gap-1.5 text-xs whitespace-nowrap text-slate-500">
              {telefone(c.telefone)}
              {c.fila && <ChipFila fila={c.fila} pequeno />}
            </div>
          </div>
          {c.atendente ? (
            <span className="flex items-center gap-1.5 rounded-full bg-emerald-50 py-0.5 pr-2.5 pl-0.5 text-xs font-medium text-emerald-800">
              <Avatar id={c.atendente.id} nome={c.atendente.nome} status={c.atendente.status} tamanho="sm" />
              {minha ? 'Com você' : `Com ${c.atendente.nome.split(' ')[0]}`}
            </span>
          ) : (
            <EtiquetaEstado estado={c.estado} />
          )}
          {!minha && c.estado !== 'HUMANO' && c.estado !== 'ENCERRADA' && (
            <Botao tipo="principal" onClick={() => assumir.mutate()} carregando={assumir.isPending}>
              Assumir
            </Botao>
          )}
          {podeTransferir && (
            <Botao onClick={() => setModal('transferir')}>
              <IconeTransferir className="h-4 w-4" />
              Transferir
            </Botao>
          )}
          {(minha || (gestor && c.estado === 'HUMANO')) && (
            <Botao onClick={() => devolver.mutate()} carregando={devolver.isPending} titulo="A assistente virtual volta a responder">
              Devolver à IA
            </Botao>
          )}
          {c.estado !== 'ENCERRADA' && (minha || gestor || c.estado !== 'HUMANO') && (
            <Botao onClick={() => setModal('encerrar')}>Encerrar</Botao>
          )}
        </div>
        <SeletorEtiquetas conversaId={c.id} atuais={c.etiquetas} />
      </div>
      {erro && <div className="bg-red-50 px-4 py-1.5 text-xs text-red-700">{erro.message}</div>}

      <div className="fundo-whatsapp rolagem-fina min-h-0 flex-1 space-y-1.5 overflow-y-auto px-4 py-3">
        {linhaDoTempo(c).map((item) =>
          item.tipo === 'mensagem' ? (
            <BolhaPainel key={`m${item.m.id}`} mensagem={item.m} />
          ) : (
            <LinhaEvento key={`e${item.e.id}`} evento={item.e} />
          ),
        )}
        <div ref={fimRef} />
      </div>

      <Compositor key={`${c.id}-${minha}`} conversaId={c.id} podeResponder={minha} motivoBloqueio={bloqueio} />

      {modal === 'transferir' && <ModalTransferir conversa={c} aoFechar={() => setModal(null)} />}
      {modal === 'encerrar' && <ModalEncerrar conversaId={c.id} aoFechar={() => setModal(null)} />}
    </div>
  )
}

function textoEvento(e: Evento) {
  const quem = e.atendente ? e.atendente.split(' ')[0] : null
  switch (e.motivo) {
    case 'CLIENTE_PEDIU_HUMANO':
      return `Paciente pediu atendimento · fila ${e.fila ?? ''}`
    case 'IA_SEM_RESPOSTA':
      return `A IA não soube responder · fila ${e.fila ?? ''}`
    case 'ENCAMINHADA_PELA_IA':
      return `A IA encaminhou para ${e.fila ?? 'a fila'}`
    case 'DISTRIBUIDA':
      return `Distribuída automaticamente para ${e.paraAtendente}`
    case 'ATENDENTE_ASSUMIU':
      return `${e.paraAtendente} assumiu a conversa`
    case 'TRANSFERIDA_ATENDENTE':
      return `${quem ?? 'Alguém'} transferiu para ${e.paraAtendente}`
    case 'TRANSFERIDA_FILA':
      return `${quem ?? 'Alguém'} transferiu para a fila ${e.fila}`
    case 'ATENDENTE_DEVOLVEU':
      return `${quem ?? 'Alguém'} devolveu para a IA`
    case 'ENCERRADA_PELO_ATENDENTE':
      return `${quem ?? 'Alguém'} encerrou · ${e.detalhe ?? ''}`
    case 'CLIENTE_SAIU_DA_FILA':
      return 'Paciente saiu da fila e voltou para a IA'
    default:
      return ROTULO_MOTIVO[e.motivo] ?? e.motivo
  }
}

function LinhaEvento({ evento: e }: { evento: Evento }) {
  return (
    <div className="flex justify-center py-1">
      <span className="rounded-full bg-white/80 px-3 py-1 text-center text-[11px] text-slate-600 shadow-sm">
        {textoEvento(e)} · {hora(e.criadoEm)}
      </span>
    </div>
  )
}

function rotuloOrigem(m: Mensagem) {
  if (m.autor === 'ATENDENTE') return m.nomeAutor
  if (m.autor !== 'BOT') return null
  switch (m.origemResposta) {
    case 'groq':
      return `Assistente virtual · ${m.modelo ?? 'IA'}`
    case 'simulado':
      return 'Assistente virtual'
    case 'memoria':
      return 'Assistente virtual · resposta aprovada'
    default:
      return 'Assistente virtual · mensagem automática'
  }
}

function BolhaPainel({ mensagem: m }: { mensagem: Mensagem }) {
  const queryClient = useQueryClient()
  const avaliar = useMutation({
    mutationFn: ({ avaliacao, correcao }: { avaliacao: 'CERTA' | 'ERRADA'; correcao?: string }) =>
      api.avaliarMensagem(m.conversaId, m.id, { avaliacao, correcao }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversa', m.conversaId] })
      queryClient.invalidateQueries({ queryKey: ['memoria'] })
      queryClient.invalidateQueries({ queryKey: ['pendentes'] })
    },
  })

  if (m.autor === 'NOTA') {
    return (
      <div className="entrar flex justify-center">
        <div className="w-full max-w-[85%] rounded-lg border border-amber-200 bg-amber-50 px-3 py-1.5 text-sm shadow-sm">
          <div className="text-[11px] font-semibold text-amber-800">📝 Nota interna · {m.nomeAutor}</div>
          <div className="break-words whitespace-pre-wrap text-amber-950">{m.texto}</div>
          <div className="text-right text-[10px] text-amber-700">{hora(m.criadoEm)}</div>
        </div>
      </div>
    )
  }

  const doCliente = m.autor === 'CLIENTE'
  const origem = rotuloOrigem(m)
  const daIa = m.autor === 'BOT' && ['groq', 'simulado', 'memoria'].includes(m.origemResposta ?? '')
  return (
    <div className={`entrar flex ${doCliente ? 'justify-start' : 'justify-end'}`}>
      <div
        className={`max-w-[75%] rounded-lg px-2.5 pt-1.5 pb-1 text-sm shadow-sm ${
          doCliente ? 'rounded-tl-none bg-white' : m.autor === 'ATENDENTE' ? 'rounded-tr-none bg-emerald-100' : 'rounded-tr-none bg-zap-bolha'
        }`}
      >
        {origem && <div className="text-[11px] font-semibold text-emerald-800">{origem}</div>}
        <div className="break-words whitespace-pre-wrap">
          <TextoWhatsApp texto={m.texto} />
        </div>
        {m.opcoes && (
          <div className="mt-1 flex flex-wrap gap-1">
            {m.opcoes.map((o) => (
              <span key={o.id} className="rounded border border-slate-300 bg-white/70 px-1.5 text-[11px] text-slate-600">
                {o.titulo}
              </span>
            ))}
          </div>
        )}
        {m.fontes && m.fontes.length > 0 && <div className="mt-1 text-[10px] text-slate-500">📄 Fonte: {m.fontes.join(' · ')}</div>}
        <div className="mt-0.5 text-right text-[10px] text-slate-500">{hora(m.criadoEm)}</div>
        {daIa && (
          <AvaliacaoResposta
            avaliacao={m.avaliacao}
            enviando={avaliar.isPending}
            onAvaliar={(avaliacao, correcao) => avaliar.mutate({ avaliacao, correcao })}
          />
        )}
      </div>
    </div>
  )
}

// ------------------------------------------------------------------ ficha do contato

function PainelContato({ id }: { id: number }) {
  const queryClient = useQueryClient()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const conversa = useQuery({ queryKey: ['conversa', id], queryFn: () => api.conversa(id) })
  const lead = conversa.data?.lead
  const [observacao, setObservacao] = useState('')

  useEffect(() => setObservacao(lead?.observacao ?? ''), [lead?.id, lead?.observacao])

  const salvar = useMutation({
    mutationFn: (dados: { status?: StatusLead; interesse?: string; observacao?: string }) => api.atualizarLead(lead!.id, dados),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversa', id] })
      queryClient.invalidateQueries({ queryKey: ['leads'] })
    },
  })

  if (!lead || !config.data) return <div />
  const eventos = conversa.data!.eventos

  return (
    <div className="rolagem-fina h-full space-y-4 overflow-y-auto">
      <Cartao titulo="Contato">
        <div className="space-y-3 p-4 text-sm">
          <div>
            <div className="font-semibold">{lead.nome ?? 'Sem nome'}</div>
            <div className="text-slate-500">{telefone(lead.telefone)}</div>
            <div className="text-xs text-slate-400">Primeiro contato em {dataHora(lead.criadoEm)}</div>
          </div>
          <label className="block">
            <span className="text-xs text-slate-500">Procura</span>
            <select
              value={lead.interesse ?? ''}
              onChange={(e) => salvar.mutate({ interesse: e.target.value })}
              className="mt-0.5 w-full rounded-md border border-slate-200 px-2 py-1.5"
            >
              <option value="" disabled>
                Não informado
              </option>
              {Object.entries(config.data.interesses).map(([codigo, rotulo]) => (
                <option key={codigo} value={codigo}>
                  {rotulo}
                </option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="text-xs text-slate-500">Situação</span>
            <select
              value={lead.status}
              onChange={(e) => salvar.mutate({ status: e.target.value as StatusLead })}
              className="mt-0.5 w-full rounded-md border border-slate-200 px-2 py-1.5"
            >
              {config.data.statusLead.map((s) => (
                <option key={s} value={s}>
                  {ROTULO_STATUS[s]}
                </option>
              ))}
            </select>
          </label>
          <label className="block">
            <span className="text-xs text-slate-500">Anotações do contato</span>
            <textarea
              value={observacao}
              onChange={(e) => setObservacao(e.target.value)}
              onBlur={() => observacao !== (lead.observacao ?? '') && salvar.mutate({ observacao })}
              rows={3}
              placeholder="Ex.: avaliação marcada para quinta"
              className="mt-0.5 w-full rounded-md border border-slate-200 px-2 py-1.5"
            />
          </label>
          {salvar.isError && <p className="text-xs text-red-600">{salvar.error.message}</p>}
        </div>
      </Cartao>
      <CartaoResumo conversaId={id} />
      {config.data.agendamentoOnline && <CartaoConsultas conversaId={id} leadId={lead.id} />}
      <Cartao titulo="Caminho da conversa">
        <ol className="relative space-y-3 p-4 text-xs text-slate-600">
          {eventos.length === 0 && <li>Só a assistente virtual atendeu até agora.</li>}
          {eventos.map((e) => (
            <li key={e.id} className="border-l-2 border-slate-200 pl-3">
              <div className="font-medium text-slate-700">{textoEvento(e)}</div>
              {e.detalhe && e.motivo !== 'ENCERRADA_PELO_ATENDENTE' && <div className="mt-0.5 italic text-slate-500">“{e.detalhe}”</div>}
              <div className="text-slate-400">{dataHora(e.criadoEm)}</div>
            </li>
          ))}
        </ol>
      </Cartao>
    </div>
  )
}
