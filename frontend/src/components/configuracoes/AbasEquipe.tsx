import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Cor, type Etiqueta, type RespostaRapida } from '../../lib/api'
import { COR, CORES } from '../../lib/formatar'
import { Cartao, ChipCor } from '../Etiquetas'
import { Botao } from '../Modal'

const ENTRADA = 'rounded-md border border-slate-200 px-2.5 py-1.5 text-sm outline-none focus:border-zap-verde'

export function AbaEtiquetas() {
  const queryClient = useQueryClient()
  const etiquetas = useQuery({ queryKey: ['etiquetas'], queryFn: api.etiquetas })
  const uso = useQuery({ queryKey: ['etiquetas-uso'], queryFn: api.usoEtiquetas })
  const [editando, setEditando] = useState<{ id?: number; nome: string; cor: Cor } | null>(null)
  const pronto = () => {
    queryClient.invalidateQueries({ queryKey: ['etiquetas'] })
    queryClient.invalidateQueries({ queryKey: ['etiquetas-uso'] })
    queryClient.invalidateQueries({ queryKey: ['conversas'] })
    setEditando(null)
  }
  const salvar = useMutation({ mutationFn: () => api.salvarEtiqueta(editando!), onSuccess: pronto })
  const apagar = useMutation({ mutationFn: (e: Etiqueta) => api.removerEtiqueta(e.id), onSuccess: pronto })

  return (
    <Cartao
      titulo="Etiquetas das conversas"
      acao={<Botao tipo="principal" onClick={() => setEditando({ nome: '', cor: 'azul' })}>Nova etiqueta</Botao>}
    >
      <p className="px-4 pt-3 text-sm text-slate-500">
        A equipe marca as conversas (ex.: “Orçamento enviado”) e depois filtra por elas na caixa de entrada.
      </p>
      {editando && (
        <div className="m-4 flex flex-wrap items-center gap-3 rounded-lg bg-slate-50 p-3">
          <input
            value={editando.nome}
            onChange={(e) => setEditando({ ...editando, nome: e.target.value })}
            placeholder="Nome da etiqueta"
            className={ENTRADA}
            autoFocus
            maxLength={40}
          />
          <div className="flex gap-1.5">
            {CORES.map((c) => (
              <button
                key={c}
                onClick={() => setEditando({ ...editando, cor: c })}
                aria-label={c}
                className={`h-6 w-6 rounded-full ${COR[c].ponto} ${editando.cor === c ? 'ring-2 ring-slate-800 ring-offset-2' : ''}`}
              />
            ))}
          </div>
          {editando.nome && <ChipCor nome={editando.nome} cor={editando.cor} />}
          <span className="ml-auto flex gap-2">
            <Botao onClick={() => setEditando(null)}>Cancelar</Botao>
            <Botao tipo="principal" onClick={() => salvar.mutate()} carregando={salvar.isPending} desativado={!editando.nome.trim()}>
              Salvar
            </Botao>
          </span>
          {salvar.isError && <p className="w-full text-sm text-red-600">{salvar.error.message}</p>}
        </div>
      )}
      <ul className="divide-y divide-slate-100">
        {etiquetas.data?.map((e) => (
          <li key={e.id} className="flex items-center gap-3 px-4 py-2.5">
            <ChipCor nome={e.nome} cor={e.cor} />
            <span className="text-xs text-slate-500">{uso.data?.[e.id] ?? 0} conversa(s)</span>
            <span className="ml-auto flex gap-3 text-xs">
              <button onClick={() => setEditando({ id: e.id, nome: e.nome, cor: e.cor })} className="font-medium text-zap-verde hover:underline">
                Editar
              </button>
              <button onClick={() => apagar.mutate(e)} className="text-slate-400 hover:text-red-600">
                Apagar
              </button>
            </span>
          </li>
        ))}
      </ul>
    </Cartao>
  )
}

export function AbaRespostasRapidas() {
  const queryClient = useQueryClient()
  const respostas = useQuery({ queryKey: ['respostas-rapidas'], queryFn: api.respostasRapidas })
  const [editando, setEditando] = useState<Partial<RespostaRapida> | null>(null)
  const pronto = () => {
    queryClient.invalidateQueries({ queryKey: ['respostas-rapidas'] })
    setEditando(null)
  }
  const salvar = useMutation({
    mutationFn: () => api.salvarRespostaRapida({ id: editando!.id, atalho: editando!.atalho ?? '', titulo: editando!.titulo ?? '', texto: editando!.texto ?? '' }),
    onSuccess: pronto,
  })
  const apagar = useMutation({ mutationFn: (id: number) => api.removerRespostaRapida(id), onSuccess: pronto })

  return (
    <Cartao titulo="Respostas rápidas" acao={<Botao tipo="principal" onClick={() => setEditando({})}>Nova resposta</Botao>}>
      <p className="px-4 pt-3 text-sm text-slate-500">
        Na conversa, a equipe digita <span className="font-mono text-emerald-700">/</span> e escolhe o texto pronto.
      </p>
      {editando && (
        <div className="m-4 space-y-2 rounded-lg bg-slate-50 p-3">
          <div className="flex gap-2">
            <span className="flex items-center rounded-md border border-slate-200 bg-white pl-2 text-sm">
              <span className="font-mono text-slate-400">/</span>
              <input
                value={editando.atalho ?? ''}
                onChange={(e) => setEditando({ ...editando, atalho: e.target.value.replace(/\s/g, '').toLowerCase() })}
                placeholder="atalho"
                className="w-32 px-1 py-1.5 font-mono outline-none"
                autoFocus
              />
            </span>
            <input
              value={editando.titulo ?? ''}
              onChange={(e) => setEditando({ ...editando, titulo: e.target.value })}
              placeholder="Título (ex.: Confirmar consulta)"
              className={`${ENTRADA} flex-1`}
            />
          </div>
          <textarea
            value={editando.texto ?? ''}
            onChange={(e) => setEditando({ ...editando, texto: e.target.value })}
            rows={3}
            placeholder="Texto que vai para o paciente"
            className={`${ENTRADA} w-full`}
          />
          <div className="flex justify-end gap-2">
            <Botao onClick={() => setEditando(null)}>Cancelar</Botao>
            <Botao tipo="principal" onClick={() => salvar.mutate()} carregando={salvar.isPending}>
              Salvar
            </Botao>
          </div>
          {salvar.isError && <p className="text-sm text-red-600">{salvar.error.message}</p>}
        </div>
      )}
      <ul className="divide-y divide-slate-100">
        {respostas.data?.map((r) => (
          <li key={r.id} className="flex gap-3 px-4 py-3">
            <span className="w-28 shrink-0 font-mono text-sm text-emerald-700">/{r.atalho}</span>
            <span className="min-w-0 flex-1">
              <span className="block text-sm font-medium">{r.titulo}</span>
              <span className="block text-sm text-slate-500">{r.texto}</span>
            </span>
            <span className="flex shrink-0 gap-3 text-xs">
              <button onClick={() => setEditando(r)} className="font-medium text-zap-verde hover:underline">
                Editar
              </button>
              <button onClick={() => apagar.mutate(r.id)} className="text-slate-400 hover:text-red-600">
                Apagar
              </button>
            </span>
          </li>
        ))}
      </ul>
    </Cartao>
  )
}
