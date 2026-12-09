import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type ResultadoTeste } from '../../lib/api'
import { TextoWhatsApp } from '../TextoWhatsApp'
import { AvaliacaoResposta } from '../AvaliacaoResposta'


const ORIGEM: Record<string, string> = {
  memoria: '🧠 Memória: resposta aprovada antes, sem chamar a IA (0 token)',
  groq: '⚡ IA · Groq',
  simulado: '🤖 IA simulada (sem chave da Groq)',
  orientacao: '🧭 Orientação da equipe',
}

export function AbaTestar() {
  const queryClient = useQueryClient()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const [pergunta, setPergunta] = useState('')
  const [resultado, setResultado] = useState<{ pergunta: string; dados: ResultadoTeste } | null>(null)
  const [avaliado, setAvaliado] = useState<'CERTA' | 'ERRADA' | null>(null)
  const [rascunhos, setRascunhos] = useState(false)

  const testar = useMutation({
    mutationFn: (p: string) => api.testarComRascunhos(p, rascunhos),
    onSuccess: (dados, p) => {
      setResultado({ pergunta: p, dados })
      setAvaliado(null)
    },
  })
  const avaliar = useMutation({
    mutationFn: ({ avaliacao, correcao }: { avaliacao: 'CERTA' | 'ERRADA'; correcao?: string }) =>
      api.avaliarTeste({
        pergunta: resultado!.pergunta,
        resposta: resultado!.dados.resposta,
        avaliacao,
        correcao,
        fontes: resultado!.dados.fontes,
        faqId: resultado!.dados.faqId,
        documentoIds: resultado!.dados.documentoIds,
        modelo: resultado!.dados.modelo,
      }),
    onSuccess: (_, v) => {
      setAvaliado(v.avaliacao)
      queryClient.invalidateQueries({ queryKey: ['memoria'] })
      queryClient.invalidateQueries({ queryKey: ['pendentes'] })
    },
  })

  function enviar(e: FormEvent) {
    e.preventDefault()
    if (pergunta.trim().length >= 2) testar.mutate(pergunta.trim())
  }

  const r = resultado?.dados
  const podeAvaliar = r && r.intencao === 'responder' && r.origem !== 'memoria'

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_1fr]">
      <div className="space-y-3">
        <p className="text-sm text-slate-500">
          Pergunte como se fosse um cliente e veja a resposta e de onde ela veio. Se estiver certa, aprove: a IA guarda
          e responde igual da próxima vez.
        </p>
        <form onSubmit={enviar} className="flex gap-2">
          <input
            value={pergunta}
            onChange={(e) => setPergunta(e.target.value)}
            placeholder="Ex.: Vocês fazem porta de correr de vidro?"
            aria-label="Pergunta de teste"
            className="flex-1 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm outline-none focus:border-zap-verde"
          />
          <button
            disabled={testar.isPending}
            className="rounded-lg bg-zap-verde px-4 text-sm font-semibold text-white disabled:opacity-50"
          >
            {testar.isPending ? 'Pensando…' : 'Perguntar'}
          </button>
        </form>
        <div className="flex flex-wrap gap-1.5">
          {(config.data?.exemplosTeste ?? []).map((e) => (
            <button
              key={e}
              onClick={() => {
                setPergunta(e)
                testar.mutate(e)
              }}
              className="rounded-full border border-slate-200 bg-white px-2.5 py-1 text-xs hover:border-zap-verde"
            >
              {e}
            </button>
          ))}
        </div>
        <label className="flex items-center gap-2 text-xs text-slate-600">
          <input type="checkbox" checked={rascunhos} onChange={(e) => setRascunhos(e.target.checked)} />
          Incluir orientações em rascunho (teste antes de publicar; pacientes não são afetados)
        </label>
        {testar.isError && <p className="text-sm text-red-600">{testar.error.message}</p>}

        {r && (
          <div className="entrar space-y-2 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="text-xs font-medium text-slate-500">
              {ORIGEM[r.origem] ?? r.origem}
              {r.modelo && ` · ${r.modelo}`}
              {r.rota && ` · pergunta ${r.rota}`}
              {r.similaridadeMemoria !== null && ` · ${Math.round(r.similaridadeMemoria * 100)}% parecida`}
            </div>
            {r.intencao === 'encaminhar' && (
              <div className="rounded-lg border border-violet-200 bg-violet-50 px-3 py-2 text-sm text-violet-900">
                🧭 A orientação <strong>“{r.orientacao}”</strong> mandaria esta conversa direto para a fila <strong>{r.fila}</strong>, sem passar pela IA.
              </div>
            )}
            {r.intencao !== 'encaminhar' && (
              <div className="rounded-lg bg-zap-bolha px-3 py-2 text-sm">
                <TextoWhatsApp texto={r.resposta} />
              </div>
            )}
            {r.fontes.length > 0 && <div className="text-xs text-slate-500">📄 Fonte: {r.fontes.join(' · ')}</div>}
            {r.orientacoesSeguidas.length > 0 && (
              <div className="text-xs text-slate-500">🧭 Seguiu: {r.orientacoesSeguidas.join(' · ')}</div>
            )}
            {podeAvaliar && (
              <AvaliacaoResposta
                avaliacao={avaliado}
                enviando={avaliar.isPending}
                onAvaliar={(avaliacao, correcao) => avaliar.mutate({ avaliacao, correcao })}
              />
            )}
            {r.intencao === 'nao_sei' && (
              <p className="text-xs text-amber-800">Quando um cliente fizer esta pergunta, ela aparece em “Sem resposta” para você ensinar.</p>
            )}
          </div>
        )}
      </div>

      <details className="group space-y-2 self-start">
        <summary className="cursor-pointer text-sm font-semibold text-slate-700 select-none">
          De onde a IA tirou a resposta <span className="font-normal text-slate-400">(detalhes)</span>
        </summary>
        {!r && <p className="text-sm text-slate-500">Faça uma pergunta para ver os trechos dos documentos que a IA consultou.</p>}
        {r && r.trechos.length === 0 && <p className="text-sm text-slate-500">Nenhum trecho com essas palavras.</p>}
        {r?.trechos.map((t, i) => (
          <div key={t.id} className="rounded-xl border border-slate-200 bg-white p-3 text-sm shadow-sm">
            <div className="mb-1 flex items-center justify-between gap-2 text-xs">
              <span className="font-medium text-slate-700">
                #{i + 1} · {t.documento}
              </span>
              <span className="flex items-center gap-1.5 text-slate-500" title="Quanto das palavras importantes da pergunta aparece no trecho">
                {Math.round(t.cobertura * 100)}% da pergunta
                <span className="inline-block h-1.5 w-16 rounded-full bg-slate-100">
                  <span className="block h-1.5 rounded-full bg-zap-verde" style={{ width: `${t.cobertura * 100}%` }} />
                </span>
              </span>
            </div>
            <p className="line-clamp-4 whitespace-pre-line text-slate-600">{t.texto}</p>
          </div>
        ))}
      </details>
    </div>
  )
}
