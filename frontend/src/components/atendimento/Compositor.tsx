import { useMemo, useState, type FormEvent, type KeyboardEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type SugestaoCopiloto } from '../../lib/api'

/**
 * Caixa de resposta: "Responder" vai para o WhatsApp do paciente; "Nota interna" fica só para a equipe.
 * Digitando "/" aparecem as respostas rápidas (setas + Enter para escolher).
 */
export function Compositor({ conversaId, podeResponder, motivoBloqueio }: {
  conversaId: number
  podeResponder: boolean
  motivoBloqueio: React.ReactNode
}) {
  const queryClient = useQueryClient()
  const respostas = useQuery({ queryKey: ['respostas-rapidas'], queryFn: api.respostasRapidas })
  const [modo, setModo] = useState<'responder' | 'nota'>(podeResponder ? 'responder' : 'nota')
  const [texto, setTexto] = useState('')
  const [indice, setIndice] = useState(0)
  const [copiloto, setCopiloto] = useState<SugestaoCopiloto | null>(null)

  const sugerir = useMutation({
    mutationFn: () => api.sugerirResposta(conversaId),
    onSuccess: (s) => {
      setCopiloto(s)
      if (s.texto) {
        setModo('responder')
        setTexto(s.texto)
      }
    },
  })

  const enviar = useMutation({
    mutationFn: (t: string) => (modo === 'nota' ? api.nota(conversaId, t) : api.responder(conversaId, t)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversa', conversaId] })
      queryClient.invalidateQueries({ queryKey: ['conversas'] })
    },
  })

  const busca = texto.startsWith('/') && !texto.includes(' ') ? texto.slice(1).toLowerCase() : null
  const sugestoes = useMemo(
    () =>
      busca === null
        ? []
        : (respostas.data ?? []).filter((r) => r.atalho.includes(busca) || r.titulo.toLowerCase().includes(busca)).slice(0, 6),
    [busca, respostas.data],
  )

  function submeter(e?: FormEvent) {
    e?.preventDefault()
    const valor = texto.trim()
    if (!valor || (modo === 'responder' && !podeResponder)) return
    setTexto('')
    setCopiloto(null)
    enviar.mutate(valor)
  }

  function tecla(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (sugestoes.length) {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault()
        setIndice((i) => (i + (e.key === 'ArrowDown' ? 1 : sugestoes.length - 1)) % sugestoes.length)
        return
      }
      if (e.key === 'Enter' || e.key === 'Tab') {
        e.preventDefault()
        setTexto(sugestoes[Math.min(indice, sugestoes.length - 1)].texto)
        setIndice(0)
        return
      }
    }
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submeter()
    }
  }

  const nota = modo === 'nota'
  return (
    <div className={`relative border-t ${nota ? 'border-amber-200 bg-amber-50' : 'border-slate-100 bg-white'}`}>
      {sugestoes.length > 0 && (
        <div className="absolute right-2 bottom-full left-2 mb-1 overflow-hidden rounded-lg bg-white shadow-lg ring-1 ring-black/5">
          <div className="border-b border-slate-100 px-3 py-1.5 text-[11px] font-semibold tracking-wide text-slate-400 uppercase">
            Respostas rápidas
          </div>
          {sugestoes.map((r, i) => (
            <button
              key={r.id}
              onMouseDown={(e) => {
                e.preventDefault()
                setTexto(r.texto)
              }}
              className={`block w-full px-3 py-2 text-left text-sm ${i === indice ? 'bg-emerald-50' : 'hover:bg-slate-50'}`}
            >
              <span className="font-mono text-xs text-emerald-700">/{r.atalho}</span>{' '}
              <span className="font-medium">{r.titulo}</span>
              <span className="block truncate text-xs text-slate-500">{r.texto}</span>
            </button>
          ))}
        </div>
      )}
      <div className="flex gap-1 px-3 pt-2 text-xs">
        <button
          onClick={() => setModo('responder')}
          className={`rounded-md px-2 py-1 font-medium whitespace-nowrap ${!nota ? 'bg-emerald-100 text-emerald-800' : 'text-slate-500 hover:bg-white/60'}`}
        >
          Responder
        </button>
        <button
          onClick={() => setModo('nota')}
          className={`rounded-md px-2 py-1 font-medium whitespace-nowrap ${nota ? 'bg-amber-200 text-amber-900' : 'text-slate-500 hover:bg-slate-100'}`}
        >
          Nota interna
        </button>
        {podeResponder && (
          <button
            onClick={() => sugerir.mutate()}
            disabled={sugerir.isPending}
            title="A IA escreve um rascunho com base na base de conhecimento. Você revisa antes de enviar."
            className="rounded-md px-2 py-1 font-medium whitespace-nowrap text-violet-700 hover:bg-violet-50 disabled:opacity-50"
          >
            {sugerir.isPending ? 'Pensando…' : '✨ Sugerir resposta'}
          </button>
        )}
        <span className="ml-auto hidden self-center text-right text-slate-400 sm:inline">
          {nota ? 'Só a equipe vê' : 'Digite / para respostas rápidas'}
        </span>
      </div>
      {copiloto && (
        <div className="mx-3 mt-2 flex items-start gap-2 rounded-lg bg-violet-50 px-3 py-1.5 text-xs text-violet-900">
          <span className="flex-1">
            {copiloto.texto
              ? <>✨ Rascunho para “{copiloto.pergunta}”{copiloto.fontes.length > 0 && <> · 📄 {copiloto.fontes.join(' · ')}</>}. Revise antes de enviar.</>
              : <>✨ {copiloto.aviso}</>}
          </span>
          <button onClick={() => setCopiloto(null)} aria-label="Fechar sugestão" className="text-violet-500">✕</button>
        </div>
      )}
      {!nota && !podeResponder ? (
        <div className="px-3 py-3 text-center text-sm text-slate-500">{motivoBloqueio}</div>
      ) : (
        <form onSubmit={submeter} className="flex items-end gap-2 p-2">
          <textarea
            value={texto}
            onChange={(e) => {
              setTexto(e.target.value)
              setIndice(0)
            }}
            onKeyDown={tecla}
            rows={texto.length > 110 || texto.includes('\n') ? 4 : 2}
            placeholder={nota ? 'Escreva um recado para a equipe…' : 'Escreva a resposta para o paciente…'}
            aria-label={nota ? 'Nota interna' : 'Resposta'}
            className={`flex-1 resize-none rounded-lg border px-3 py-2 text-sm outline-none ${
              nota ? 'border-amber-300 bg-white focus:border-amber-500' : 'border-slate-200 focus:border-zap-verde'
            }`}
          />
          <button
            disabled={!texto.trim() || enviar.isPending}
            className={`rounded-lg px-4 py-2 text-sm font-semibold text-white disabled:bg-slate-300 ${nota ? 'bg-amber-600' : 'bg-zap-verde'}`}
          >
            {nota ? 'Salvar nota' : 'Enviar'}
          </button>
        </form>
      )}
      {enviar.isError && <p className="px-3 pb-2 text-xs text-red-600">{enviar.error.message}</p>}
    </div>
  )
}
