import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../lib/api'
import { Cartao } from '../Etiquetas'
import { Botao, Modal } from '../Modal'

const ROTULO = { AGENDADO: 'Agendada', COMPARECEU: 'Compareceu', FALTOU: 'Faltou', CANCELADO: 'Cancelada' } as const

const quando = (iso: string) =>
  new Date(iso).toLocaleString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })

/** Consultas do paciente e botão para marcar uma avaliação sem sair da conversa. */
export function CartaoConsultas({ conversaId, leadId }: { conversaId: number; leadId: number }) {
  const consultas = useQuery({ queryKey: ['agenda', 'contato', leadId], queryFn: () => api.agendaDoContato(leadId) })
  const [marcando, setMarcando] = useState(false)
  const lista = consultas.data ?? []

  return (
    <Cartao
      titulo="Consultas"
      acao={<button onClick={() => setMarcando(true)} className="text-xs font-semibold text-zap-verde hover:underline">+ Marcar</button>}
    >
      <ul className="space-y-2 p-4 text-sm">
        {lista.length === 0 && <li className="text-xs text-slate-500">Nenhuma consulta marcada.</li>}
        {lista.map((a) => (
          <li key={a.id} className={`flex items-center justify-between gap-2 ${a.status === 'CANCELADO' ? 'text-slate-400 line-through' : ''}`}>
            <span>
              <span className="font-medium">{quando(a.inicio)}</span>
              <span className="block text-xs text-slate-500">{a.servico}</span>
            </span>
            <span className="text-xs text-slate-500">{ROTULO[a.status]}</span>
          </li>
        ))}
      </ul>
      {marcando && <ModalMarcar conversaId={conversaId} aoFechar={() => setMarcando(false)} />}
    </Cartao>
  )
}

function ModalMarcar({ conversaId, aoFechar }: { conversaId: number; aoFechar: () => void }) {
  const queryClient = useQueryClient()
  const livres = useQuery({ queryKey: ['agenda', 'livres'], queryFn: () => api.horariosLivres(18) })
  const [escolhido, setEscolhido] = useState<string | null>(null)
  const [servico, setServico] = useState('')
  const marcar = useMutation({
    mutationFn: () => api.marcarConsulta({ conversaId, inicio: escolhido!, servico: servico.trim() || undefined }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agenda'] })
      queryClient.invalidateQueries({ queryKey: ['conversa', conversaId] })
      aoFechar()
    },
    onError: () => queryClient.invalidateQueries({ queryKey: ['agenda', 'livres'] }),
  })

  return (
    <Modal
      titulo="Marcar consulta"
      aoFechar={aoFechar}
      rodape={
        <>
          <Botao onClick={aoFechar}>Cancelar</Botao>
          <Botao tipo="principal" desativado={!escolhido} carregando={marcar.isPending} onClick={() => marcar.mutate()}>
            Marcar e avisar o paciente
          </Botao>
        </>
      }
    >
      <div className="space-y-3 text-sm">
        <p className="text-slate-500">Próximos horários livres. O paciente recebe a confirmação no WhatsApp, em seu nome.</p>
        {livres.isLoading && <p className="text-slate-500">Carregando…</p>}
        {livres.data?.length === 0 && <p className="text-slate-500">Nenhum horário livre nos próximos 14 dias.</p>}
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {livres.data?.map((h) => (
            <button
              key={h.inicio}
              onClick={() => setEscolhido(h.inicio)}
              className={`rounded-lg border px-2 py-2 text-center ${escolhido === h.inicio ? 'border-zap-verde bg-emerald-50 font-semibold text-emerald-900' : 'border-slate-200 hover:border-zap-verde'}`}
            >
              {h.rotulo}
            </button>
          ))}
        </div>
        <label className="block space-y-1">
          <span className="text-xs text-slate-500">Serviço (opcional; sem preencher, usa o interesse do paciente)</span>
          <input value={servico} onChange={(e) => setServico(e.target.value)} maxLength={60}
            className="w-full rounded-lg border border-slate-200 px-3 py-2 outline-none focus:border-zap-verde" placeholder="Ex.: Avaliação" />
        </label>
        {marcar.isError && <p className="text-red-600">{marcar.error.message}</p>}
      </div>
    </Modal>
  )
}
