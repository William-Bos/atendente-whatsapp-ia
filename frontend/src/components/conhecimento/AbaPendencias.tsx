import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Pendente } from '../../lib/api'
import { dataHora, telefone } from '../../lib/formatar'

export function AbaPendencias() {
  const pendentes = useQuery({ queryKey: ['pendentes'], queryFn: api.pendentes })
  const lista = pendentes.data ?? []
  return (
    <div className="space-y-3">
      <p className="text-sm text-slate-500">
        Perguntas que a IA não soube responder ou que alguém marcou como erradas. Quando alguém da equipe já respondeu
        o paciente, a resposta aparece como sugestão. Ensine: ela vai para a memória e o próximo paciente já recebe
        a resposta.
      </p>
      {lista.length === 0 && (
        <p className="rounded-xl border border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">
          Nenhuma pendência. 🎉
        </p>
      )}
      {lista.map((p) => (
        <ItemPendente key={p.id} pendente={p} />
      ))}
    </div>
  )
}

function ItemPendente({ pendente: p }: { pendente: Pendente }) {
  const queryClient = useQueryClient()
  const [resposta, setResposta] = useState(p.sugestao ?? '')
  const atualizar = () => {
    queryClient.invalidateQueries({ queryKey: ['pendentes'] })
    queryClient.invalidateQueries({ queryKey: ['memoria'] })
  }
  const ensinar = useMutation({ mutationFn: () => api.ensinar(p.id, resposta), onSuccess: atualizar })
  const descartar = useMutation({ mutationFn: () => api.descartarPendente(p.id), onSuccess: atualizar })

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="font-medium">“{p.texto}”</div>
          <div className="text-xs text-slate-500">
            {p.motivo === 'RESPOSTA_ERRADA' ? '👎 Resposta marcada como errada' : '🤷 A IA não soube responder'} ·{' '}
            {p.telefone === 'teste' ? 'tela de teste' : telefone(p.telefone)} · {dataHora(p.criadoEm)}
          </div>
          {p.respostaErrada && <div className="mt-1 text-xs text-red-700 line-through">{p.respostaErrada}</div>}
          {p.sugestao && (
            <div className="mt-2 rounded-lg bg-violet-50 px-3 py-2 text-xs text-violet-900">
              💡 <strong>Sugestão:</strong> {p.sugestaoAutor} respondeu isto ao paciente. Revise e ensine a IA para ela
              responder sozinha da próxima vez.
            </div>
          )}
        </div>
        <button onClick={() => descartar.mutate()} className="shrink-0 text-sm text-slate-500 underline">
          Descartar
        </button>
      </div>
      <div className="mt-2 flex gap-2">
        <textarea
          value={resposta}
          onChange={(e) => setResposta(e.target.value)}
          placeholder="Resposta certa para ensinar a IA"
          aria-label={`Resposta para ${p.texto}`}
          rows={resposta.length > 90 ? 2 : 1}
          className="flex-1 resize-none rounded-lg border border-slate-200 px-3 py-1.5 text-sm"
        />
        <button
          disabled={resposta.trim().length < 3 || ensinar.isPending}
          onClick={() => ensinar.mutate()}
          className="rounded-lg bg-zap-verde px-3 text-sm font-semibold text-white disabled:bg-slate-300"
        >
          Ensinar
        </button>
      </div>
      {ensinar.isError && <p className="mt-1 text-xs text-red-600">{ensinar.error.message}</p>}
    </div>
  )
}
