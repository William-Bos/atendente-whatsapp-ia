import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../lib/api'
import { dataHora } from '../../lib/formatar'
import { TextoWhatsApp } from '../TextoWhatsApp'

export function AbaMemoria() {
  const queryClient = useQueryClient()
  const memoria = useQuery({ queryKey: ['memoria'], queryFn: api.memoria })
  const atualizar = () => queryClient.invalidateQueries({ queryKey: ['memoria'] })
  const alternar = useMutation({
    mutationFn: ({ id, ativa }: { id: number; ativa: boolean }) => api.atualizarMemoria(id, { ativa }),
    onSuccess: atualizar,
  })
  const remover = useMutation({ mutationFn: api.removerMemoria, onSuccess: atualizar })

  const lista = memoria.data ?? []
  const ativas = lista.filter((m) => m.ativa)
  const usos = ativas.reduce((soma, m) => soma + m.usos, 0)

  return (
    <div className="space-y-3">
      <p className="text-sm text-slate-500">
        Respostas que alguém marcou como certas (ou corrigiu). Quando um cliente pergunta algo parecido, o bot responde
        daqui na hora, sem chamar a IA. Se o documento ou a pergunta frequente de origem mudar, a memória vence sozinha.
      </p>
      <div className="flex flex-wrap gap-3 text-sm">
        <span className="rounded-lg bg-white px-3 py-2 shadow-sm">
          <strong>{ativas.length}</strong> respostas ativas
        </span>
        <span className="rounded-lg bg-white px-3 py-2 shadow-sm">
          <strong>{usos}</strong> vezes respondido sem chamar a IA
        </span>
      </div>
      {lista.length === 0 && (
        <p className="rounded-xl border border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">
          Nada na memória ainda. Marque 👍 numa resposta da IA no painel de atendimento ou na aba Testar a IA.
        </p>
      )}
      {lista.map((m) => (
        <div key={m.id} className={`rounded-xl border bg-white p-4 shadow-sm ${m.ativa ? 'border-slate-200' : 'border-dashed border-slate-300 opacity-60'}`}>
          <div className="flex items-start gap-3">
            <div className="min-w-0 flex-1 space-y-1">
              <div className="font-medium">“{m.pergunta}”</div>
              <div className="text-sm text-slate-600">
                <TextoWhatsApp texto={m.resposta} />
              </div>
              <div className="flex flex-wrap gap-x-3 text-xs text-slate-500">
                <span>{m.origem === 'aprovada' ? '👍 Resposta da IA aprovada' : '✍️ Escrita por uma pessoa'}</span>
                {m.aprovadaPor && <span>por {m.aprovadaPor}</span>}
                {m.modelo && <span>modelo {m.modelo}</span>}
                <span>usada {m.usos}×</span>
                {m.fontes.length > 0 && <span>📄 {m.fontes.join(' · ')}</span>}
                <span>{dataHora(m.criadoEm)}</span>
              </div>
              {!m.ativa && m.motivoInativa && <div className="text-xs text-amber-800">Inativa: {m.motivoInativa}</div>}
            </div>
            <div className="flex shrink-0 gap-2 text-sm">
              <button onClick={() => alternar.mutate({ id: m.id, ativa: !m.ativa })} className="text-zap-verde underline">
                {m.ativa ? 'Desativar' : 'Reativar'}
              </button>
              <button onClick={() => remover.mutate(m.id)} className="text-slate-500 underline hover:text-red-600">
                Apagar
              </button>
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}
