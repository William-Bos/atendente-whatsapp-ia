import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../lib/api'
import { dataHora, percentual } from '../../lib/formatar'

export function AbaProva() {
  const queryClient = useQueryClient()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const ultima = useQuery({ queryKey: ['prova'], queryFn: api.ultimaProva })
  const [detalhe, setDetalhe] = useState<string | null>(null)
  const rodar = useMutation({
    mutationFn: api.rodarProva,
    onSuccess: (r) => queryClient.setQueryData(['prova'], r),
  })
  const prova = ultima.data
  const semGroq = (config.data?.modelosProva.length ?? 0) <= 1

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <p className="max-w-3xl text-sm text-slate-500">
          As respostas da memória viram gabarito. Cada modelo responde as mesmas perguntas, sem memória e sem reserva,
          e ganha nota pelo quanto cobre os fatos da resposta aprovada (números e palavras importantes). Rode de novo
          depois de mudar documentos ou de trocar de modelo para ver se algo piorou.
        </p>
        <button
          onClick={() => rodar.mutate()}
          disabled={rodar.isPending}
          className="rounded-lg bg-zap-verde px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
        >
          {rodar.isPending ? 'Rodando a prova…' : 'Rodar a prova agora'}
        </button>
      </div>
      {semGroq && (
        <p className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-900">
          Sem <code>GROQ_API_KEY</code>, a prova roda só na IA simulada. Com a chave, entram os modelos da Groq:{' '}
          llama-3.1-8b-instant, llama-3.3-70b-versatile, openai/gpt-oss-20b e openai/gpt-oss-120b (configurável).
        </p>
      )}
      {rodar.isError && <p className="text-sm text-red-600">{rodar.error.message}</p>}
      {!prova && !rodar.isPending && <p className="text-sm text-slate-500">Nenhuma prova rodada ainda.</p>}
      {prova && (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-4 py-2.5 text-sm text-slate-500">
            {prova.perguntas.length} perguntas · {dataHora(prova.criadoEm)} · acerto = nota ≥ {percentual(prova.notaParaAcerto)}
          </div>
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-2 font-medium">Modelo</th>
                <th className="px-4 py-2 font-medium">Acertos</th>
                <th className="px-4 py-2 font-medium">Tempo médio</th>
                <th className="px-4 py-2 font-medium">Tokens por resposta</th>
                <th className="px-4 py-2" />
              </tr>
            </thead>
            <tbody>
              {prova.modelos.map((m, i) => (
                <tr key={m.modelo} className="border-t border-slate-100 align-top">
                  <td className="px-4 py-2 font-medium">
                    {i === 0 && '🏆 '}
                    {m.modelo}
                  </td>
                  <td className="px-4 py-2">
                    <div className="flex items-center gap-2">
                      <span className="inline-block h-2 w-24 rounded-full bg-slate-100">
                        <span className="block h-2 rounded-full bg-zap-verde" style={{ width: `${m.taxaAcerto * 100}%` }} />
                      </span>
                      {m.acertos}/{m.total} ({percentual(m.taxaAcerto)})
                    </div>
                  </td>
                  <td className="px-4 py-2 tabular-nums">{m.tempoMedioMs !== null ? `${m.tempoMedioMs} ms` : '—'}</td>
                  <td className="px-4 py-2 tabular-nums">{m.tokensMedios ?? '—'}</td>
                  <td className="px-4 py-2 text-right">
                    <button onClick={() => setDetalhe(detalhe === m.modelo ? null : m.modelo)} className="text-zap-verde underline">
                      {detalhe === m.modelo ? 'Fechar' : 'Ver respostas'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {detalhe && (
            <div className="space-y-2 border-t border-slate-100 bg-slate-50 p-4">
              {prova.modelos
                .find((m) => m.modelo === detalhe)!
                .respostas.map((r) => {
                  const pergunta = prova.perguntas.find((p) => p.memoriaId === r.memoriaId)
                  return (
                    <div key={r.memoriaId} className="rounded-lg bg-white p-3 text-xs shadow-sm">
                      <div className="font-medium text-slate-700">
                        {r.acertou ? '✅' : '❌'} “{pergunta?.pergunta}” · nota {percentual(r.nota)}
                      </div>
                      <div className="mt-1 text-slate-600">{r.erro ? `Erro: ${r.erro}` : r.resposta || '(não respondeu)'}</div>
                      <div className="mt-1 text-slate-400">Gabarito: {pergunta?.esperada}</div>
                    </div>
                  )
                })}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
