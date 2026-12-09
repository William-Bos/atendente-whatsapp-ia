import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../lib/api'
import { Botao, Modal } from '../Modal'

export function ModalEncerrar({ conversaId, aoFechar }: { conversaId: number; aoFechar: () => void }) {
  const queryClient = useQueryClient()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const [motivo, setMotivo] = useState('')
  const [observacao, setObservacao] = useState('')
  const encerrar = useMutation({
    mutationFn: () => api.encerrar(conversaId, motivo, observacao.trim() || undefined),
    onSuccess: () => {
      for (const chave of ['conversas', 'conversa', 'contagem', 'equipe', 'filas']) queryClient.invalidateQueries({ queryKey: [chave] })
      aoFechar()
    },
  })
  return (
    <Modal
      titulo="Encerrar atendimento"
      aoFechar={aoFechar}
      largura="max-w-md"
      rodape={
        <>
          <Botao onClick={aoFechar}>Cancelar</Botao>
          <Botao tipo="principal" desativado={!motivo} carregando={encerrar.isPending} onClick={() => encerrar.mutate()}>
            Encerrar
          </Botao>
        </>
      }
    >
      <p className="mb-3 text-sm text-slate-600">Como terminou? O motivo entra nos relatórios.</p>
      <div className="grid grid-cols-2 gap-2">
        {config.data?.motivosEncerramento.map((m) => (
          <button
            key={m}
            onClick={() => setMotivo(m)}
            className={`rounded-lg border px-3 py-2 text-left text-sm transition ${
              motivo === m ? 'border-zap-verde bg-emerald-50 font-medium ring-1 ring-zap-verde' : 'border-slate-200 hover:bg-slate-50'
            }`}
          >
            {m}
          </button>
        ))}
      </div>
      <textarea
        value={observacao}
        onChange={(e) => setObservacao(e.target.value)}
        rows={2}
        placeholder="Observação (opcional)"
        className="mt-3 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-zap-verde"
      />
      <p className="mt-2 text-xs text-slate-500">O paciente recebe uma mensagem de despedida. Se escrever de novo, a assistente virtual atende.</p>
      {encerrar.isError && <p className="mt-2 text-sm text-red-600">{encerrar.error.message}</p>}
    </Modal>
  )
}
