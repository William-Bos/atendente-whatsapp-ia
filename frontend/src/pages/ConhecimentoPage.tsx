import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Faq } from '../lib/api'
import { Cartao } from '../components/Etiquetas'
import { TextoWhatsApp } from '../components/TextoWhatsApp'

const VAZIA: Omit<Faq, 'id'> = { pergunta: '', resposta: '', palavrasChave: [], ativo: true }

export function ConhecimentoPage() {
  const queryClient = useQueryClient()
  const faqs = useQuery({ queryKey: ['faqs'], queryFn: api.faqs })
  const [editando, setEditando] = useState<Faq | Omit<Faq, 'id'> | null>(null)
  const [chaves, setChaves] = useState('')

  const salvar = useMutation({
    mutationFn: (faq: Faq | Omit<Faq, 'id'>) => ('id' in faq ? api.salvarFaq(faq) : api.criarFaq(faq)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['faqs'] })
      setEditando(null)
    },
  })
  const remover = useMutation({
    mutationFn: api.removerFaq,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['faqs'] }),
  })

  function abrir(faq: Faq | Omit<Faq, 'id'>) {
    setEditando(faq)
    setChaves(faq.palavrasChave.join(', '))
  }

  function enviar(e: FormEvent) {
    e.preventDefault()
    if (!editando) return
    salvar.mutate({ ...editando, palavrasChave: chaves.split(',').map((c) => c.trim()).filter(Boolean) })
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_420px]">
      <div className="space-y-3">
        <div className="flex items-end justify-between gap-4">
          <div>
            <h1 className="text-lg font-semibold">Base de conhecimento</h1>
            <p className="text-sm text-slate-500">
              A IA só responde o que está aqui. O que não estiver, ela passa para um consultor em vez de inventar.
            </p>
          </div>
          <button
            onClick={() => abrir(VAZIA)}
            className="shrink-0 rounded-lg bg-zap-verde px-3 py-2 text-sm font-semibold text-white hover:bg-zap-verde-escuro"
          >
            + Nova pergunta
          </button>
        </div>
        {faqs.data?.map((f) => (
          <div key={f.id} className={`rounded-xl border bg-white p-4 shadow-sm ${f.ativo ? 'border-slate-200' : 'border-dashed border-slate-300 opacity-60'}`}>
            <div className="flex items-start gap-3">
              <div className="min-w-0 flex-1">
                <div className="font-medium">
                  {f.pergunta} {!f.ativo && <span className="text-xs font-normal text-slate-500">(desativada)</span>}
                </div>
                <div className="mt-1 text-sm text-slate-600">
                  <TextoWhatsApp texto={f.resposta} />
                </div>
                <div className="mt-2 flex flex-wrap gap-1">
                  {f.palavrasChave.map((c) => (
                    <span key={c} className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px] text-slate-600">
                      {c}
                    </span>
                  ))}
                </div>
              </div>
              <div className="flex shrink-0 gap-2 text-sm">
                <button onClick={() => abrir(f)} className="text-zap-verde underline">
                  Editar
                </button>
                <button
                  onClick={() => window.confirm(`Remover "${f.pergunta}"?`) && remover.mutate(f.id)}
                  className="text-slate-500 underline hover:text-red-600"
                >
                  Remover
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="lg:sticky lg:top-6 lg:self-start">
        {editando ? (
          <Cartao titulo={'id' in editando ? 'Editar pergunta' : 'Nova pergunta'}>
            <form onSubmit={enviar} className="space-y-3 p-4 text-sm">
              <label className="block">
                <span className="text-xs text-slate-500">Pergunta</span>
                <input
                  value={editando.pergunta}
                  onChange={(e) => setEditando({ ...editando, pergunta: e.target.value })}
                  className="mt-0.5 w-full rounded-md border border-slate-200 px-2 py-1.5"
                  required
                  minLength={3}
                />
              </label>
              <label className="block">
                <span className="text-xs text-slate-500">Resposta (aceita *negrito* do WhatsApp)</span>
                <textarea
                  value={editando.resposta}
                  onChange={(e) => setEditando({ ...editando, resposta: e.target.value })}
                  rows={5}
                  className="mt-0.5 w-full rounded-md border border-slate-200 px-2 py-1.5"
                  required
                  minLength={3}
                />
              </label>
              <label className="block">
                <span className="text-xs text-slate-500">Palavras-chave, separadas por vírgula</span>
                <input
                  value={chaves}
                  onChange={(e) => setChaves(e.target.value)}
                  placeholder="prazo, entrega, quanto tempo"
                  className="mt-0.5 w-full rounded-md border border-slate-200 px-2 py-1.5"
                />
                <span className="mt-1 block text-xs text-slate-400">
                  Usadas pela IA simulada. Com a Groq, o modelo lê a pergunta e a resposta inteiras.
                </span>
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={editando.ativo}
                  onChange={(e) => setEditando({ ...editando, ativo: e.target.checked })}
                />
                Ativa (a IA pode usar)
              </label>
              {salvar.isError && <p className="text-xs text-red-600">{salvar.error.message}</p>}
              <div className="flex gap-2">
                <button
                  disabled={salvar.isPending}
                  className="rounded-lg bg-zap-verde px-4 py-2 font-semibold text-white disabled:opacity-50"
                >
                  Salvar
                </button>
                <button type="button" onClick={() => setEditando(null)} className="rounded-lg border border-slate-200 px-4 py-2">
                  Cancelar
                </button>
              </div>
            </form>
          </Cartao>
        ) : (
          <div className="rounded-xl border border-dashed border-slate-300 bg-white/50 p-6 text-sm text-slate-500">
            Escolha uma pergunta para editar ou crie uma nova. Mudanças valem na hora para a próxima mensagem do cliente.
          </div>
        )}
      </div>
    </div>
  )
}
