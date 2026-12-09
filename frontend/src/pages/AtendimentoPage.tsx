import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type ConversaResumo, type Estado, type Mensagem, type StatusLead } from '../lib/api'
import { useAtendente } from '../lib/atendente'
import { useAgora } from '../lib/agora'
import { Cartao, EtiquetaEstado } from '../components/Etiquetas'
import { TextoWhatsApp } from '../components/TextoWhatsApp'
import { AvaliacaoResposta } from '../components/AvaliacaoResposta'
import { duracao, hora, ROTULO_MOTIVO, ROTULO_STATUS, telefone } from '../lib/formatar'

const GRUPOS: { estado: Estado; titulo: string; vazio: string }[] = [
  { estado: 'FILA', titulo: 'Fila de espera', vazio: 'Ninguém esperando 🎉' },
  { estado: 'HUMANO', titulo: 'Em atendimento', vazio: 'Nenhuma conversa com atendente' },
  { estado: 'BOT', titulo: 'Com a IA', vazio: 'Nenhuma conversa com a IA agora' },
  { estado: 'ENCERRADA', titulo: 'Encerradas', vazio: 'Nenhuma conversa encerrada' },
]

export function AtendimentoPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const [atendente, setAtendente] = useAtendente(config.data?.atendentes)
  const conversas = useQuery({ queryKey: ['conversas'], queryFn: api.conversas })
  const selecionada = id ? Number(id) : null

  const proxima = useMutation({
    mutationFn: () => api.assumirProxima(atendente),
    onSuccess: (c) => {
      queryClient.invalidateQueries({ queryKey: ['conversas'] })
      navigate(`/atendimento/${c.id}`)
    },
  })

  const lista = conversas.data ?? []
  const naFila = lista.filter((c) => c.estado === 'FILA').length

  return (
    // Consulta de contêiner: com o celular de teste aberto ao lado, a ficha do contato some e a conversa não espreme
    <div className="@container">
    <div className="grid h-[calc(100vh-3rem)] min-h-[600px] gap-4 @2xl:grid-cols-[260px_1fr] @6xl:grid-cols-[330px_1fr_300px]">
      <div className="flex min-h-0 flex-col rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="space-y-2 border-b border-slate-100 p-3">
          <label className="flex items-center gap-2 text-sm">
            <span className="text-slate-500">Você é</span>
            <select
              value={atendente}
              onChange={(e) => setAtendente(e.target.value)}
              className="flex-1 rounded-md border border-slate-200 bg-white px-2 py-1 font-medium"
            >
              {config.data?.atendentes.map((a) => (
                <option key={a}>{a}</option>
              ))}
            </select>
          </label>
          <button
            onClick={() => proxima.mutate()}
            disabled={!naFila || proxima.isPending}
            className="w-full rounded-lg bg-zap-verde py-2 text-sm font-semibold text-white transition hover:bg-zap-verde-escuro disabled:bg-slate-300"
          >
            {naFila ? `Atender próximo da fila (${naFila})` : 'Fila vazia'}
          </button>
          {proxima.isError && <p className="text-xs text-red-600">{proxima.error.message}</p>}
        </div>
        <div className="rolagem-fina min-h-0 flex-1 overflow-y-auto">
          {GRUPOS.map((g) => {
            const doGrupo = lista.filter((c) => c.estado === g.estado)
            if (g.estado === 'ENCERRADA' && doGrupo.length === 0) return null
            return (
              <div key={g.estado}>
                <div className="sticky top-0 z-[1] flex items-center justify-between bg-slate-50 px-3 py-1.5 text-xs font-semibold tracking-wide text-slate-500 uppercase">
                  {g.titulo}
                  <span>{doGrupo.length}</span>
                </div>
                {doGrupo.length === 0 && <p className="px-3 py-3 text-xs text-slate-400">{g.vazio}</p>}
                {doGrupo.map((c) => (
                  <ItemConversa key={c.id} conversa={c} ativa={c.id === selecionada} eu={atendente} />
                ))}
              </div>
            )
          })}
        </div>
      </div>

      {selecionada ? (
        <Chat key={selecionada} id={selecionada} atendente={atendente} />
      ) : (
        <div className="flex items-center justify-center rounded-xl border border-dashed border-slate-300 bg-white/50 p-8 text-center text-sm text-slate-500">
          <div>
            <p className="mb-1 text-base font-medium text-slate-700">Escolha uma conversa</p>
            <p>
              As conversas chegam aqui na hora. Para testar, clique em <strong>Testar como cliente</strong> e peça
              para falar com um atendente.
            </p>
          </div>
        </div>
      )}

      <div className="hidden min-h-0 @6xl:block">{selecionada && <PainelLead id={selecionada} />}</div>
    </div>
    </div>
  )
}

function ItemConversa({ conversa: c, ativa, eu }: { conversa: ConversaResumo; ativa: boolean; eu: string }) {
  const agora = useAgora()
  const espera = c.entrouFilaEm ? (agora - new Date(c.entrouFilaEm).getTime()) / 1000 : 0
  return (
    <Link
      to={`/atendimento/${c.id}`}
      className={`entrar block border-b border-slate-100 px-3 py-2.5 transition ${
        ativa ? 'bg-emerald-50' : 'hover:bg-slate-50'
      }`}
    >
      <div className="flex items-center gap-2">
        <span className="min-w-0 flex-1 truncate font-medium">{c.lead.nome ?? telefone(c.telefone)}</span>
        {c.estado === 'FILA' && (
          <span className={`text-xs font-semibold ${espera > 300 ? 'text-red-600' : 'text-amber-700'}`}>
            ⏱ {duracao(espera)}
          </span>
        )}
        {c.estado === 'HUMANO' && (
          <span className={`text-xs ${c.atendente === eu ? 'font-semibold text-emerald-700' : 'text-slate-500'}`}>
            {c.atendente === eu ? 'Você' : c.atendente}
          </span>
        )}
        {c.naoLidas > 0 && c.estado !== 'BOT' && c.estado !== 'ENCERRADA' && (
          <span className="rounded-full bg-zap-claro px-1.5 text-xs font-bold text-white">{c.naoLidas}</span>
        )}
      </div>
      <div className="truncate text-xs text-slate-500">{c.ultimaMensagem?.replace(/[*_~]/g, '')}</div>
      {c.estado === 'FILA' && c.motivoFila && (
        <div className="mt-0.5 text-[11px] text-amber-800">
          {c.posicaoFila}º · {ROTULO_MOTIVO[c.motivoFila]}
        </div>
      )}
    </Link>
  )
}

function Chat({ id, atendente }: { id: number; atendente: string }) {
  const queryClient = useQueryClient()
  const [texto, setTexto] = useState('')
  const fimRef = useRef<HTMLDivElement>(null)
  const conversa = useQuery({ queryKey: ['conversa', id], queryFn: () => api.conversa(id) })
  const c = conversa.data

  const aposAcao = () => {
    queryClient.invalidateQueries({ queryKey: ['conversa', id] })
    queryClient.invalidateQueries({ queryKey: ['conversas'] })
  }
  const assumir = useMutation({ mutationFn: () => api.assumir(id, atendente), onSuccess: aposAcao })
  const devolver = useMutation({ mutationFn: () => api.devolver(id, atendente), onSuccess: aposAcao })
  const encerrar = useMutation({ mutationFn: () => api.encerrar(id, atendente), onSuccess: aposAcao })
  const responder = useMutation({
    mutationFn: (t: string) => api.responder(id, atendente, t),
    onSuccess: aposAcao,
  })
  const marcarLida = useMutation({ mutationFn: () => api.marcarLida(id) })

  const minha = c?.estado === 'HUMANO' && c.atendente === atendente
  const erro = [assumir, devolver, encerrar, responder].find((m) => m.isError)?.error

  useEffect(() => {
    fimRef.current?.scrollIntoView({ block: 'end' })
  }, [c?.mensagens.length])

  useEffect(() => {
    if (minha && c && c.naoLidas > 0 && !marcarLida.isPending) marcarLida.mutate()
  }, [minha, c?.naoLidas]) // eslint-disable-line react-hooks/exhaustive-deps

  if (conversa.isError) return <div className="p-6 text-sm text-red-600">Conversa não encontrada.</div>
  if (!c) return <div className="rounded-xl bg-white p-6 text-sm text-slate-500">Carregando…</div>

  function enviar(e: FormEvent) {
    e.preventDefault()
    const valor = texto.trim()
    if (!valor) return
    setTexto('')
    responder.mutate(valor)
  }

  return (
    <div className="flex min-h-0 flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
      <div className="flex flex-wrap items-center gap-2 border-b border-slate-100 px-4 py-2.5">
        <div className="min-w-0 flex-1">
          <div className="truncate font-semibold">{c.lead.nome ?? 'Cliente sem nome'}</div>
          <div className="text-xs text-slate-500">{telefone(c.telefone)}</div>
        </div>
        <EtiquetaEstado estado={c.estado} />
        {c.estado !== 'HUMANO' && c.estado !== 'ENCERRADA' && (
          <Botao principal onClick={() => assumir.mutate()} carregando={assumir.isPending}>
            Assumir conversa
          </Botao>
        )}
        {c.estado === 'HUMANO' && !minha && <span className="text-sm text-slate-500">Com {c.atendente}</span>}
        {minha && (
          <Botao onClick={() => devolver.mutate()} carregando={devolver.isPending}>
            Devolver para a IA
          </Botao>
        )}
        {(minha || c.estado === 'FILA' || c.estado === 'BOT') && (
          <Botao onClick={() => encerrar.mutate()} carregando={encerrar.isPending}>
            Encerrar
          </Botao>
        )}
      </div>
      {erro && <div className="bg-red-50 px-4 py-1.5 text-xs text-red-700">{erro.message}</div>}

      <div className="fundo-whatsapp rolagem-fina min-h-0 flex-1 space-y-1.5 overflow-y-auto px-4 py-3">
        {c.mensagens.map((m) => (
          <BolhaPainel key={m.id} mensagem={m} atendente={atendente} />
        ))}
        <div ref={fimRef} />
      </div>

      {minha ? (
        <form onSubmit={enviar} className="flex gap-2 border-t border-slate-100 p-2">
          <input
            value={texto}
            onChange={(e) => setTexto(e.target.value)}
            placeholder={`Responder como ${atendente}…`}
            aria-label="Resposta do atendente"
            className="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-zap-verde"
            autoFocus
          />
          <button
            disabled={!texto.trim() || responder.isPending}
            className="rounded-lg bg-zap-verde px-4 text-sm font-semibold text-white disabled:bg-slate-300"
          >
            Enviar
          </button>
        </form>
      ) : (
        <div className="border-t border-slate-100 bg-slate-50 px-4 py-3 text-center text-xs text-slate-500">
          {c.estado === 'HUMANO'
            ? `Somente ${c.atendente} pode responder esta conversa.`
            : c.estado === 'ENCERRADA'
              ? 'Conversa encerrada. Se o cliente escrever de novo, ela volta para a IA.'
              : 'Assuma a conversa para responder. Enquanto isso, a IA continua atendendo.'}
        </div>
      )}
    </div>
  )
}

function rotuloOrigem(m: Mensagem) {
  if (m.autor === 'ATENDENTE') return m.nomeAutor
  if (m.autor !== 'BOT') return null
  switch (m.origemResposta) {
    case 'groq':
      return `IA · Groq · ${m.modelo ?? ''}`
    case 'simulado':
      return 'IA · simulada'
    case 'memoria':
      return 'Memória · resposta aprovada (sem chamar a IA)'
    default:
      return 'Bot · regra'
  }
}

function BolhaPainel({ mensagem: m, atendente }: { mensagem: Mensagem; atendente: string }) {
  const queryClient = useQueryClient()
  const doCliente = m.autor === 'CLIENTE'
  const origem = rotuloOrigem(m)
  const daIa = m.autor === 'BOT' && ['groq', 'simulado', 'memoria'].includes(m.origemResposta ?? '')
  const avaliar = useMutation({
    mutationFn: ({ avaliacao, correcao }: { avaliacao: 'CERTA' | 'ERRADA'; correcao?: string }) =>
      api.avaliarMensagem(m.conversaId, m.id, { avaliacao, atendente, correcao }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversa', m.conversaId] })
      queryClient.invalidateQueries({ queryKey: ['memoria'] })
      queryClient.invalidateQueries({ queryKey: ['pendentes'] })
    },
  })
  return (
    <div className={`entrar flex ${doCliente ? 'justify-start' : 'justify-end'}`}>
      <div
        className={`max-w-[75%] rounded-lg px-2.5 pt-1.5 pb-1 text-sm shadow-sm ${
          doCliente
            ? 'rounded-tl-none bg-white'
            : m.autor === 'ATENDENTE'
              ? 'rounded-tr-none bg-emerald-100'
              : 'rounded-tr-none bg-zap-bolha'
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
        {m.fontes && m.fontes.length > 0 && (
          <div className="mt-1 text-[10px] text-slate-500">📄 Fonte: {m.fontes.join(' · ')}</div>
        )}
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

function Botao({
  children,
  onClick,
  carregando,
  principal,
}: {
  children: React.ReactNode
  onClick: () => void
  carregando?: boolean
  principal?: boolean
}) {
  return (
    <button
      onClick={onClick}
      disabled={carregando}
      className={`rounded-lg px-3 py-1.5 text-sm font-medium transition disabled:opacity-50 ${
        principal
          ? 'bg-zap-verde text-white hover:bg-zap-verde-escuro'
          : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
      }`}
    >
      {children}
    </button>
  )
}

function PainelLead({ id }: { id: number }) {
  const queryClient = useQueryClient()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const conversa = useQuery({ queryKey: ['conversa', id], queryFn: () => api.conversa(id) })
  const lead = conversa.data?.lead
  const [observacao, setObservacao] = useState('')

  useEffect(() => setObservacao(lead?.observacao ?? ''), [lead?.id, lead?.observacao])

  const salvar = useMutation({
    mutationFn: (dados: { status?: StatusLead; interesse?: string; observacao?: string }) =>
      api.atualizarLead(lead!.id, dados),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversa', id] })
      queryClient.invalidateQueries({ queryKey: ['leads'] })
    },
  })

  if (!lead || !config.data) return <div />

  return (
    <div className="space-y-4 overflow-y-auto">
      <Cartao titulo="Contato">
        <div className="space-y-3 p-4 text-sm">
          <div>
            <div className="font-semibold">{lead.nome ?? 'Sem nome'}</div>
            <div className="text-slate-500">{telefone(lead.telefone)}</div>
          </div>
          <label className="block">
            <span className="text-xs text-slate-500">Interesse</span>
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
            <span className="text-xs text-slate-500">Status</span>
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
            <span className="text-xs text-slate-500">Anotações</span>
            <textarea
              value={observacao}
              onChange={(e) => setObservacao(e.target.value)}
              onBlur={() => observacao !== (lead.observacao ?? '') && salvar.mutate({ observacao })}
              rows={3}
              placeholder="Ex.: medição marcada para quinta"
              className="mt-0.5 w-full rounded-md border border-slate-200 px-2 py-1.5"
            />
          </label>
          {salvar.isError && <p className="text-xs text-red-600">{salvar.error.message}</p>}
        </div>
      </Cartao>
      <Cartao titulo="Histórico">
        <ol className="space-y-1.5 p-4 text-xs text-slate-600">
          {conversa.data!.eventos.length === 0 && <li>Só a IA atendeu até agora.</li>}
          {conversa.data!.eventos.map((e) => (
            <li key={e.id}>
              <span className="text-slate-400">{hora(e.criadoEm)}</span> {ROTULO_MOTIVO[e.motivo]}
              {e.atendente && ` · ${e.atendente}`}
            </li>
          ))}
        </ol>
      </Cartao>
    </div>
  )
}
