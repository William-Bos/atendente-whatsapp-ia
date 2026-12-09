import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type ConversaDetalhe } from '../../lib/api'
import { COR, ROTULO_STATUS_ATENDENTE } from '../../lib/formatar'
import { Avatar } from '../Etiquetas'
import { Botao, Modal } from '../Modal'

type Destino = { tipo: 'fila'; id: number } | { tipo: 'pessoa'; id: number }

/** Transferir para outra fila (a conversa volta a esperar e entra na distribuição) ou direto para uma pessoa. */
export function ModalTransferir({ conversa, aoFechar }: { conversa: ConversaDetalhe; aoFechar: () => void }) {
  const queryClient = useQueryClient()
  const filas = useQuery({ queryKey: ['filas'], queryFn: api.filas })
  const equipe = useQuery({ queryKey: ['equipe'], queryFn: api.equipe })
  const [aba, setAba] = useState<'fila' | 'pessoa'>('fila')
  const [destino, setDestino] = useState<Destino | null>(null)
  const [nota, setNota] = useState('')
  const resumir = useMutation({ mutationFn: () => api.resumoConversa(conversa.id), onSuccess: (r) => setNota(r.texto) })

  const transferir = useMutation({
    mutationFn: () =>
      api.transferir(conversa.id, {
        ...(destino!.tipo === 'fila' ? { filaId: destino!.id } : { atendenteId: destino!.id }),
        nota: nota.trim() || undefined,
      }),
    onSuccess: () => {
      for (const chave of ['conversas', 'conversa', 'contagem', 'filas', 'equipe']) queryClient.invalidateQueries({ queryKey: [chave] })
      aoFechar()
    },
  })

  const opcao = (ativo: boolean) =>
    `flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-left text-sm transition ${
      ativo ? 'border-zap-verde bg-emerald-50 ring-1 ring-zap-verde' : 'border-slate-200 hover:bg-slate-50'
    }`

  return (
    <Modal
      titulo={`Transferir ${conversa.lead.nome ?? 'conversa'}`}
      aoFechar={aoFechar}
      rodape={
        <>
          <Botao onClick={aoFechar}>Cancelar</Botao>
          <Botao tipo="principal" desativado={!destino} carregando={transferir.isPending} onClick={() => transferir.mutate()}>
            Transferir
          </Botao>
        </>
      }
    >
      <div className="mb-3 inline-flex rounded-lg bg-slate-100 p-0.5 text-sm">
        {(['fila', 'pessoa'] as const).map((a) => (
          <button
            key={a}
            onClick={() => {
              setAba(a)
              setDestino(null)
            }}
            className={`rounded-md px-3 py-1 ${aba === a ? 'bg-white font-medium shadow-sm' : 'text-slate-600'}`}
          >
            {a === 'fila' ? 'Para outra fila' : 'Para uma pessoa'}
          </button>
        ))}
      </div>

      {aba === 'fila' ? (
        <div className="space-y-2">
          <p className="text-xs text-slate-500">A conversa volta a esperar na fila escolhida e vai para quem estiver disponível.</p>
          {filas.data
            ?.filter((f) => f.ativa)
            .map((f) => {
              const atual = conversa.estado === 'FILA' && conversa.fila?.id === f.id
              return (
                <button key={f.id} disabled={atual} onClick={() => setDestino({ tipo: 'fila', id: f.id })}
                  className={`${opcao(destino?.tipo === 'fila' && destino.id === f.id)} disabled:opacity-50`}>
                  <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${COR[f.cor].ponto}`} />
                  <span className="min-w-0 flex-1">
                    <span className="block font-medium">{f.nome}{atual && ' (fila atual)'}</span>
                    {f.descricao && <span className="block truncate text-xs text-slate-500">{f.descricao}</span>}
                  </span>
                  <span className="text-right text-xs text-slate-500">
                    <span className={f.online ? 'text-emerald-700' : 'text-slate-400'}>{f.online} disponível(is)</span>
                    <br />
                    {f.aguardando} esperando
                  </span>
                </button>
              )
            })}
        </div>
      ) : (
        <div className="space-y-2">
          <p className="text-xs text-slate-500">A conversa fica direto com a pessoa, que se apresenta ao paciente.</p>
          {equipe.data
            ?.filter((a) => a.ativo && a.id !== conversa.atendente?.id)
            .map((a) => (
              <button key={a.id} onClick={() => setDestino({ tipo: 'pessoa', id: a.id })} className={opcao(destino?.tipo === 'pessoa' && destino.id === a.id)}>
                <Avatar id={a.id} nome={a.nome} status={a.status} />
                <span className="min-w-0 flex-1">
                  <span className="block font-medium">{a.nome}</span>
                  <span className="block truncate text-xs text-slate-500">{a.filas.map((f) => f.nome).join(', ')}</span>
                </span>
                <span className="text-right text-xs text-slate-500">
                  {ROTULO_STATUS_ATENDENTE[a.status]}
                  <br />
                  <span className={a.carga >= a.limiteConversas ? 'text-red-600' : ''}>
                    {a.carga}/{a.limiteConversas} conversas
                  </span>
                </span>
              </button>
            ))}
        </div>
      )}

      <div className="mt-4">
        <div className="flex flex-wrap items-center gap-x-1">
          <span className="text-sm font-medium text-slate-700">Nota para quem recebe</span>
          <span className="text-xs text-slate-400">(só a equipe vê)</span>
          <button
            type="button"
            onClick={() => resumir.mutate()}
            disabled={resumir.isPending}
            className="ml-auto rounded-md px-2 py-0.5 text-xs font-medium whitespace-nowrap text-violet-700 hover:bg-violet-50 disabled:opacity-50"
          >
            {resumir.isPending ? 'Resumindo…' : '✨ Usar o resumo da conversa'}
          </button>
        </div>
        <textarea
          value={nota}
          onChange={(e) => setNota(e.target.value)}
          aria-label="Nota para quem recebe"
          rows={nota.includes('\n') ? 5 : 2}
          placeholder="Ex.: quer parcelar o implante, já passei o valor da avaliação"
          className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-zap-verde"
        />
      </div>
      {transferir.isError && <p className="mt-2 text-sm text-red-600">{transferir.error.message}</p>}
    </Modal>
  )
}
