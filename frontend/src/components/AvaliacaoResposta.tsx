import { useState } from 'react'

type Props = {
  avaliacao: 'CERTA' | 'ERRADA' | null
  enviando?: boolean
  onAvaliar: (avaliacao: 'CERTA' | 'ERRADA', correcao?: string) => void
}

/** 👍/👎 numa resposta da IA. No 👎, dá para escrever a resposta certa (vira memória) ou só marcar (vira pendência). */
export function AvaliacaoResposta({ avaliacao, enviando, onAvaliar }: Props) {
  const [corrigindo, setCorrigindo] = useState(false)
  const [correcao, setCorrecao] = useState('')

  if (avaliacao)
    return (
      <div className={`mt-1 text-[11px] font-medium ${avaliacao === 'CERTA' ? 'text-emerald-700' : 'text-red-700'}`}>
        {avaliacao === 'CERTA' ? '✓ Aprovada: guardada na memória' : '✗ Marcada como errada'}
      </div>
    )

  if (corrigindo)
    return (
      <div className="mt-1.5 space-y-1">
        <textarea
          value={correcao}
          onChange={(e) => setCorrecao(e.target.value)}
          rows={2}
          autoFocus
          placeholder="Qual seria a resposta certa? (opcional)"
          className="w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs"
        />
        <div className="flex gap-1.5 text-[11px]">
          <button
            disabled={enviando}
            onClick={() => onAvaliar('ERRADA', correcao.trim() || undefined)}
            className="rounded bg-red-600 px-2 py-0.5 font-medium text-white disabled:opacity-50"
          >
            {correcao.trim() ? 'Salvar correção na memória' : 'Só marcar como errada'}
          </button>
          <button onClick={() => setCorrigindo(false)} className="px-1 text-slate-500">
            Cancelar
          </button>
        </div>
      </div>
    )

  return (
    <div className="mt-1 flex items-center gap-1 text-[11px] text-slate-500">
      Resposta certa?
      <button
        disabled={enviando}
        onClick={() => onAvaliar('CERTA')}
        className="rounded border border-slate-300 bg-white px-1.5 hover:border-emerald-500 hover:text-emerald-700"
        title="Certa: guarda na memória e reaproveita sem chamar a IA"
      >
        👍 Certa
      </button>
      <button
        disabled={enviando}
        onClick={() => setCorrigindo(true)}
        className="rounded border border-slate-300 bg-white px-1.5 hover:border-red-500 hover:text-red-700"
        title="Errada: corrija ou mande para as pendências da base de conhecimento"
      >
        👎 Errada
      </button>
    </div>
  )
}
