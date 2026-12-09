import { useEffect, useRef, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Mensagem, type Opcao } from '../lib/api'
import { hora } from '../lib/formatar'
import { TextoWhatsApp } from './TextoWhatsApp'

type Props = {
  telefone: string
  nomeCliente: string
  nomeLoja: string
  textoSugerido?: { texto: string; id: number } | null
}

/**
 * Tela de conversa com cara de WhatsApp. Você faz o papel do cliente: digita ou toca
 * nos botões e listas que o bot manda. As mensagens do atendente chegam pelo WebSocket.
 */
export function Celular({ telefone, nomeCliente, nomeLoja, textoSugerido }: Props) {
  const queryClient = useQueryClient()
  const [texto, setTexto] = useState('')
  const [listaAberta, setListaAberta] = useState<Mensagem | null>(null)
  const [pendente, setPendente] = useState<string | null>(null)
  const fimRef = useRef<HTMLDivElement>(null)

  const conversa = useQuery({
    queryKey: ['simulador', telefone],
    queryFn: () => api.conversaDoTelefone(telefone),
  })

  const enviar = useMutation({
    mutationFn: (corpo: { texto?: string; opcaoId?: string }) =>
      api.enviarComoCliente({ telefone, nome: nomeCliente, ...corpo }),
    onSettled: async () => {
      await queryClient.invalidateQueries({ queryKey: ['simulador', telefone] })
      setPendente(null)
    },
  })

  const mensagens = (conversa.data?.mensagens ?? []).filter((m) => m.autor !== 'SISTEMA' && m.autor !== 'NOTA')
  const ultimaComOpcoes = [...mensagens].reverse().find((m) => m.autor !== 'CLIENTE')
  const estado = conversa.data?.estado
  const atendente = estado === 'HUMANO' ? conversa.data?.atendente : null

  useEffect(() => {
    fimRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [mensagens.length, pendente])

  useEffect(() => {
    setListaAberta(null)
    setTexto('')
  }, [telefone])

  useEffect(() => {
    if (textoSugerido) setTexto(textoSugerido.texto)
  }, [textoSugerido])

  function enviarTexto(e: FormEvent) {
    e.preventDefault()
    const valor = texto.trim()
    if (!valor || enviar.isPending) return
    setTexto('')
    setPendente(valor)
    enviar.mutate({ texto: valor })
  }

  function escolher(opcao: Opcao) {
    if (enviar.isPending) return
    setListaAberta(null)
    setPendente(opcao.titulo)
    enviar.mutate({ opcaoId: opcao.id })
  }

  return (
    <div className="relative flex h-full flex-col overflow-hidden">
      <div className="flex items-center gap-3 bg-zap-verde px-3 py-2.5 text-white">
        <img src="/favicon.svg" alt="" className="h-9 w-9 rounded-full bg-white p-0.5" />
        <div className="min-w-0 flex-1 leading-tight">
          <div className="truncate font-semibold">{nomeLoja}</div>
          <div className="truncate text-xs text-white/80">
            {enviar.isPending && estado !== 'HUMANO' ? 'digitando…' : atendente ? `${atendente} está atendendo` : 'online'}
          </div>
        </div>
      </div>

      <div className="fundo-whatsapp rolagem-fina flex-1 space-y-1.5 overflow-y-auto px-3 py-3">
        <div className="mx-auto mb-2 w-fit rounded-md bg-[#ffeecd] px-3 py-1.5 text-center text-[11px] text-slate-600 shadow-sm">
          🔒 Demonstração: as mensagens são simuladas e não saem pelo WhatsApp real.
        </div>
        {mensagens.length === 0 && !pendente && (
          <div className="mx-auto mt-6 w-fit rounded-md bg-white/90 px-3 py-2 text-center text-xs text-slate-500 shadow-sm">
            Mande um <strong>oi</strong> ou faça uma pergunta 👇
          </div>
        )}
        {mensagens.map((m) => (
          <Bolha
            key={m.id}
            mensagem={m}
            ativa={m.id === ultimaComOpcoes?.id && !enviar.isPending}
            onEscolher={escolher}
            onAbrirLista={() => setListaAberta(m)}
          />
        ))}
        {pendente && (
          <>
            <div className="flex justify-end">
              <div className="max-w-[80%] rounded-lg rounded-tr-none bg-zap-bolha px-2.5 py-1.5 text-sm opacity-70 shadow-sm">
                {pendente}
              </div>
            </div>
            {estado !== 'HUMANO' && (
              <div className="flex">
                <div className="digitando flex gap-1 rounded-lg rounded-tl-none bg-white px-3 py-2.5 shadow-sm">
                  <span className="h-1.5 w-1.5 rounded-full bg-slate-500" />
                  <span className="h-1.5 w-1.5 rounded-full bg-slate-500" />
                  <span className="h-1.5 w-1.5 rounded-full bg-slate-500" />
                </div>
              </div>
            )}
          </>
        )}
        {enviar.isError && (
          <div className="mx-auto w-fit rounded bg-red-100 px-2 py-1 text-xs text-red-700">
            Não foi possível enviar: {enviar.error.message}
          </div>
        )}
        <div ref={fimRef} />
      </div>

      <form onSubmit={enviarTexto} className="flex items-center gap-2 bg-[#f0f2f5] px-2 py-2">
        <input
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
          placeholder="Mensagem"
          aria-label="Mensagem do cliente"
          className="flex-1 rounded-full bg-white px-4 py-2 text-sm outline-none placeholder:text-slate-400"
        />
        <button
          type="submit"
          disabled={!texto.trim() || enviar.isPending}
          className="flex h-10 w-10 items-center justify-center rounded-full bg-zap-verde text-white transition disabled:opacity-40"
          aria-label="Enviar"
        >
          <svg viewBox="0 0 24 24" className="h-5 w-5 fill-current">
            <path d="M2 21 23 12 2 3v7l15 2-15 2z" />
          </svg>
        </button>
      </form>

      {listaAberta && (
        <div className="absolute inset-0 z-10 flex flex-col justify-end bg-black/40" onClick={() => setListaAberta(null)}>
          <div className="max-h-[75%] overflow-hidden rounded-t-2xl bg-white" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center border-b px-4 py-3">
              <button onClick={() => setListaAberta(null)} className="mr-3 text-xl text-slate-500" aria-label="Fechar">
                ×
              </button>
              <span className="font-semibold">Ver opções</span>
            </div>
            <ul className="rolagem-fina max-h-[60vh] overflow-y-auto">
              {listaAberta.opcoes?.map((o) => (
                <li key={o.id}>
                  <button
                    onClick={() => escolher(o)}
                    className="flex w-full items-center gap-3 border-b border-slate-100 px-4 py-3 text-left hover:bg-slate-50"
                  >
                    <div className="min-w-0 flex-1">
                      <div className="text-sm font-medium">{o.titulo}</div>
                      {o.descricao && <div className="truncate text-xs text-slate-500">{o.descricao}</div>}
                    </div>
                    <span className="h-4 w-4 shrink-0 rounded-full border-2 border-slate-300" />
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  )
}

type BolhaProps = {
  mensagem: Mensagem
  ativa: boolean
  onEscolher: (o: Opcao) => void
  onAbrirLista: () => void
}

function Bolha({ mensagem: m, ativa, onEscolher, onAbrirLista }: BolhaProps) {
  const doCliente = m.autor === 'CLIENTE'

  return (
    <div className={`entrar flex ${doCliente ? 'justify-end' : 'justify-start'}`}>
      <div className="max-w-[85%]">
        <div
          className={`rounded-lg px-2.5 pt-1.5 pb-1 text-sm shadow-sm ${
            doCliente ? 'rounded-tr-none bg-zap-bolha' : 'rounded-tl-none bg-white'
          }`}
        >
          {m.autor === 'ATENDENTE' && <div className="text-xs font-semibold text-emerald-700">{m.nomeAutor}</div>}
          <div className="break-words whitespace-pre-wrap">
            <TextoWhatsApp texto={m.texto} />
          </div>
          <div className="mt-0.5 flex items-center justify-end gap-1 text-[10px] text-slate-500">
            {hora(m.criadoEm)}
            {doCliente && <span className="text-sky-500">✓✓</span>}
          </div>
          {m.tipo === 'lista' && (
            <button
              onClick={onAbrirLista}
              disabled={!ativa}
              className="mt-1 flex w-full items-center justify-center gap-1.5 border-t border-slate-100 pt-1.5 pb-0.5 text-sm font-medium text-zap-link disabled:text-slate-400"
            >
              <svg viewBox="0 0 24 24" className="h-4 w-4 fill-current">
                <path d="M3 5h2v2H3zm4 0h14v2H7zm-4 6h2v2H3zm4 0h14v2H7zm-4 6h2v2H3zm4 0h14v2H7z" />
              </svg>
              Ver opções
            </button>
          )}
        </div>
        {m.tipo === 'botoes' && (
          <div className="mt-0.5 flex flex-col gap-0.5">
            {m.opcoes?.map((o) => (
              <button
                key={o.id}
                onClick={() => onEscolher(o)}
                disabled={!ativa}
                className="rounded-lg bg-white py-2 text-sm font-medium text-zap-link shadow-sm transition hover:bg-slate-50 disabled:text-slate-400 disabled:hover:bg-white"
              >
                {o.titulo}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
