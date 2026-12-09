import { useEffect } from 'react'
import { useMutation } from '@tanstack/react-query'
import { api } from '../../lib/api'
import { Cartao } from '../Etiquetas'

/** Copiloto: resumo da conversa para quem acabou de receber o paciente. */
export function CartaoResumo({ conversaId }: { conversaId: number }) {
  const resumir = useMutation({ mutationFn: () => api.resumoConversa(conversaId) })
  const { reset } = resumir
  useEffect(() => reset(), [conversaId, reset])

  return (
    <Cartao
      titulo="Resumo"
      acao={
        <button onClick={() => resumir.mutate()} disabled={resumir.isPending} className="text-xs font-semibold text-violet-700 hover:underline disabled:opacity-50">
          {resumir.isPending ? 'Resumindo…' : resumir.data ? 'Atualizar' : '✨ Resumir'}
        </button>
      }
    >
      <div className="p-4 text-sm">
        {resumir.data ? (
          <>
            <p className="whitespace-pre-line text-slate-700">{resumir.data.texto}</p>
            <p className="mt-2 text-[11px] text-slate-400">
              {resumir.data.origem === 'groq' ? 'Feito pela IA a partir da conversa' : 'Montado a partir dos dados da conversa'}
            </p>
          </>
        ) : (
          <p className="text-xs text-slate-500">Leia a conversa em 5 segundos: quem é, o que quer e o que falta.</p>
        )}
        {resumir.isError && <p className="mt-1 text-xs text-red-600">{resumir.error.message}</p>}
      </div>
    </Cartao>
  )
}
