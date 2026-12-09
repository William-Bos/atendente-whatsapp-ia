import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Orientacao, type OrientacaoIn } from '../../lib/api'
import { useSessao } from '../../lib/sessao'
import { ChipFila } from '../Etiquetas'
import { Botao, Modal } from '../Modal'

type Rascunho = OrientacaoIn & { id?: number }

const NOVA: Rascunho = { titulo: '', instrucao: '', gatilhos: [], filaId: null, ativa: false }

export function AbaOrientacoes() {
  const { gestor } = useSessao()
  const queryClient = useQueryClient()
  const orientacoes = useQuery({ queryKey: ['orientacoes'], queryFn: api.orientacoes })
  const [editando, setEditando] = useState<Rascunho | null>(null)

  const atualizar = () => queryClient.invalidateQueries({ queryKey: ['orientacoes'] })
  const publicar = useMutation({
    mutationFn: (o: Orientacao) =>
      api.editarOrientacao(o.id, {
        titulo: o.titulo, instrucao: o.instrucao, gatilhos: o.gatilhos, filaId: o.fila?.id ?? null, ativa: !o.ativa,
      }),
    onSuccess: atualizar,
  })
  const remover = useMutation({ mutationFn: api.removerOrientacao, onSuccess: atualizar })

  const lista = orientacoes.data ?? []
  const publicadas = lista.filter((o) => o.ativa)
  const rascunhos = lista.filter((o) => !o.ativa)

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <p className="max-w-3xl text-sm text-slate-500">
          Regras de conduta que a IA segue em toda conversa, escritas como você explicaria para uma recepcionista nova.
          Uma orientação pode também <strong>encaminhar direto para uma fila</strong> quando o paciente usa certas
          palavras. Toda orientação nasce como rascunho: teste em “Testar a IA” e só depois publique.
        </p>
        {gestor && (
          <button
            onClick={() => setEditando(NOVA)}
            className="shrink-0 rounded-lg bg-zap-verde px-3 py-2 text-sm font-semibold text-white hover:bg-zap-verde-escuro"
          >
            + Nova orientação
          </button>
        )}
      </div>

      <Grupo titulo="Publicadas" descricao="Valem agora para todos os pacientes." vazio="Nenhuma orientação publicada.">
        {publicadas.map((o) => (
          <ItemOrientacao key={o.id} o={o} gestor={gestor} onEditar={() => setEditando(paraRascunho(o))}
            onAlternar={() => publicar.mutate(o)} onRemover={() => remover.mutate(o.id)} />
        ))}
      </Grupo>

      <Grupo titulo="Rascunhos" descricao="Só valem em “Testar a IA” com a opção “incluir rascunhos”." vazio="Nenhum rascunho.">
        {rascunhos.map((o) => (
          <ItemOrientacao key={o.id} o={o} gestor={gestor} onEditar={() => setEditando(paraRascunho(o))}
            onAlternar={() => publicar.mutate(o)} onRemover={() => remover.mutate(o.id)} />
        ))}
      </Grupo>

      {editando && <ModalOrientacao inicial={editando} aoFechar={() => setEditando(null)} aoSalvar={atualizar} />}
    </div>
  )
}

function paraRascunho(o: Orientacao): Rascunho {
  return { id: o.id, titulo: o.titulo, instrucao: o.instrucao, gatilhos: o.gatilhos, filaId: o.fila?.id ?? null, ativa: o.ativa }
}

function Grupo({ titulo, descricao, vazio, children }: { titulo: string; descricao: string; vazio: string; children: React.ReactNode[] }) {
  return (
    <section className="space-y-2">
      <h3 className="text-sm font-semibold text-slate-700">
        {titulo} <span className="font-normal text-slate-400">· {descricao}</span>
      </h3>
      {children.length ? <div className="grid gap-3 lg:grid-cols-2">{children}</div> : <p className="text-sm text-slate-400">{vazio}</p>}
    </section>
  )
}

function ItemOrientacao({ o, gestor, onEditar, onAlternar, onRemover }: {
  o: Orientacao
  gestor: boolean
  onEditar: () => void
  onAlternar: () => void
  onRemover: () => void
}) {
  return (
    <div className={`flex flex-col rounded-xl border bg-white p-4 shadow-sm ${o.ativa ? 'border-slate-200' : 'border-dashed border-slate-300'}`}>
      <div className="flex items-start justify-between gap-2">
        <div className="font-medium text-slate-800">{o.titulo}</div>
        <span className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold ${o.ativa ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600'}`}>
          {o.ativa ? 'Publicada' : 'Rascunho'}
        </span>
      </div>
      <p className="mt-1 flex-1 text-sm text-slate-600">{o.instrucao}</p>
      {(o.fila || o.gatilhos.length > 0) && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
          {o.gatilhos.length > 0 && <span>Quando falar</span>}
          {o.gatilhos.slice(0, 6).map((g) => (
            <span key={g} className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-700">{g}</span>
          ))}
          {o.gatilhos.length > 6 && <span>+{o.gatilhos.length - 6}</span>}
          {o.fila && (
            <>
              <span>→ vai para</span>
              <ChipFila fila={o.fila} pequeno />
            </>
          )}
        </div>
      )}
      <div className="mt-3 flex items-center justify-between gap-2 border-t border-slate-100 pt-2 text-xs text-slate-500">
        <span>{o.usos ? `Usada ${o.usos} ${o.usos === 1 ? 'vez' : 'vezes'}` : 'Ainda não usada'}</span>
        {gestor && (
          <span className="flex gap-3">
            <button onClick={onEditar} className="text-zap-verde underline">Editar</button>
            <button onClick={onAlternar} className="text-slate-600 underline">{o.ativa ? 'Voltar a rascunho' : 'Publicar'}</button>
            <button onClick={() => window.confirm(`Apagar "${o.titulo}"?`) && onRemover()} className="underline hover:text-red-600">
              Apagar
            </button>
          </span>
        )}
      </div>
    </div>
  )
}

function ModalOrientacao({ inicial, aoFechar, aoSalvar }: { inicial: Rascunho; aoFechar: () => void; aoSalvar: () => void }) {
  const filas = useQuery({ queryKey: ['filas'], queryFn: api.filas })
  const [dados, setDados] = useState(inicial)
  const [gatilhos, setGatilhos] = useState(inicial.gatilhos.join(', '))
  const salvar = useMutation({
    mutationFn: (corpo: OrientacaoIn) => (inicial.id ? api.editarOrientacao(inicial.id, corpo) : api.criarOrientacao(corpo)),
    onSuccess: () => {
      aoSalvar()
      aoFechar()
    },
  })

  function enviar(e: FormEvent) {
    e.preventDefault()
    salvar.mutate({ ...dados, gatilhos: gatilhos.split(',').map((g) => g.trim()).filter(Boolean) })
  }

  const campo = 'w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-zap-verde'
  return (
    <Modal
      titulo={inicial.id ? 'Editar orientação' : 'Nova orientação'}
      aoFechar={aoFechar}
      rodape={
        <>
          <Botao onClick={aoFechar}>Cancelar</Botao>
          <Botao tipo="principal" onClick={() => (document.getElementById('form-orientacao') as HTMLFormElement | null)?.requestSubmit()} carregando={salvar.isPending}>
            Salvar
          </Botao>
        </>
      }
    >
      <form id="form-orientacao" onSubmit={enviar} className="space-y-3 text-sm">
        <label className="block space-y-1">
          <span className="font-medium text-slate-700">Título</span>
          <input value={dados.titulo} onChange={(e) => setDados({ ...dados, titulo: e.target.value })} className={campo}
            placeholder="Ex.: Preço só depois da avaliação" />
        </label>
        <label className="block space-y-1">
          <span className="font-medium text-slate-700">O que a IA deve fazer</span>
          <textarea rows={4} value={dados.instrucao} onChange={(e) => setDados({ ...dados, instrucao: e.target.value })}
            className={campo} placeholder="Ex.: Não passe valor de tratamento. Explique que o valor sai na avaliação, que é gratuita." />
        </label>
        <div className="rounded-lg bg-slate-50 p-3">
          <div className="mb-2 font-medium text-slate-700">Encaminhar para uma fila (opcional)</div>
          <div className="grid gap-2 sm:grid-cols-[1fr_180px]">
            <input value={gatilhos} onChange={(e) => setGatilhos(e.target.value)} className={campo}
              placeholder="Palavras que disparam: dor forte, inchaço, sangrando" aria-label="Palavras que disparam" />
            <select value={dados.filaId ?? ''} onChange={(e) => setDados({ ...dados, filaId: e.target.value ? Number(e.target.value) : null })}
              className={campo} aria-label="Fila">
              <option value="">Não encaminhar</option>
              {filas.data?.map((f) => <option key={f.id} value={f.id}>{f.nome}</option>)}
            </select>
          </div>
          <p className="mt-1.5 text-xs text-slate-500">
            Separe as palavras por vírgula. Quando o paciente usar uma delas, a conversa vai direto para a fila, sem passar pela IA.
          </p>
        </div>
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={dados.ativa} onChange={(e) => setDados({ ...dados, ativa: e.target.checked })} />
          Publicar agora (deixe desmarcado para testar antes)
        </label>
        {salvar.isError && <p className="text-red-600">{salvar.error.message}</p>}
      </form>
    </Modal>
  )
}
