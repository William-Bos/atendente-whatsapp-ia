import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Atendente, type Cor, type Fila, type Papel, type StatusAtendente } from '../lib/api'
import { useSessao } from '../lib/sessao'
import { useAgora } from '../lib/agora'
import { COR, CORES, duracao, PONTO_STATUS, ROTULO_STATUS_ATENDENTE } from '../lib/formatar'
import { Avatar, Cartao, ChipFila } from '../components/Etiquetas'
import { Botao, Modal } from '../components/Modal'

export function EquipePage() {
  const { gestor } = useSessao()
  const filas = useQuery({ queryKey: ['filas'], queryFn: api.filas })
  const equipe = useQuery({ queryKey: ['equipe'], queryFn: api.equipe })
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const [editandoFila, setEditandoFila] = useState<Fila | 'nova' | null>(null)
  const [editandoPessoa, setEditandoPessoa] = useState<Atendente | 'nova' | null>(null)
  const agora = useAgora(15000)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Equipe e filas</h1>
        <p className="mt-1 text-sm text-slate-500">
          Cada fila é um setor. A conversa entra na fila pelo que o paciente procura e vai sozinha para quem está
          disponível, tem a fila e ainda tem vaga (o limite de conversas ao mesmo tempo).
        </p>
      </div>

      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="font-semibold text-slate-800">Filas</h2>
          {gestor && <Botao tipo="principal" onClick={() => setEditandoFila('nova')}>Nova fila</Botao>}
        </div>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {filas.data?.map((f) => {
            const membros = equipe.data?.filter((a) => a.ativo && a.filas.some((x) => x.id === f.id)) ?? []
            const espera = f.esperaMaisAntiga ? (agora - new Date(f.esperaMaisAntiga).getTime()) / 1000 : null
            return (
              <div key={f.id} className={`rounded-xl border bg-white p-4 shadow-sm ${f.ativa ? 'border-slate-200' : 'border-dashed border-slate-300 opacity-60'}`}>
                <div className="flex items-start gap-2">
                  <span className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${COR[f.cor].ponto}`} />
                  <div className="min-w-0 flex-1">
                    <div className="font-semibold">
                      {f.nome}
                      {f.padrao && <span className="ml-1.5 rounded bg-slate-100 px-1 text-[10px] font-medium text-slate-500">padrão</span>}
                    </div>
                    <div className="text-xs text-slate-500">{f.descricao}</div>
                  </div>
                  {gestor && (
                    <button onClick={() => setEditandoFila(f)} className="text-xs font-medium text-zap-verde hover:underline">
                      Editar
                    </button>
                  )}
                </div>
                <div className="mt-3 grid grid-cols-3 gap-2 text-center">
                  <Numero valor={f.aguardando} rotulo="esperando" alerta={f.aguardando > 0 && f.online === 0} />
                  <Numero valor={f.emAtendimento} rotulo="em atendimento" />
                  <Numero valor={f.online} rotulo="disponíveis" />
                </div>
                {espera !== null && (
                  <p className={`mt-2 text-xs ${espera > 300 ? 'text-red-600' : 'text-amber-700'}`}>
                    Esperando há mais tempo: {duracao(espera)}
                  </p>
                )}
                <div className="mt-3 flex items-center gap-1.5">
                  {membros.map((a) => (
                    <Avatar key={a.id} id={a.id} nome={a.nome} status={a.status} tamanho="sm" />
                  ))}
                  {membros.length === 0 && <span className="text-xs text-red-600">Ninguém nesta fila</span>}
                </div>
                {f.interesses.length > 0 && config.data && (
                  <p className="mt-2 text-[11px] text-slate-500">
                    Recebe: {f.interesses.map((i) => config.data!.interesses[i] ?? i).join(', ')}
                  </p>
                )}
                {f.padrao && <p className="mt-1 text-[11px] text-slate-400">e tudo que não tem fila definida</p>}
              </div>
            )
          })}
        </div>
      </section>

      <Cartao titulo="Equipe" acao={gestor && <Botao tipo="principal" onClick={() => setEditandoPessoa('nova')}>Adicionar pessoa</Botao>}>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs text-slate-500">
              <tr>
                <th className="px-4 py-2 font-medium">Pessoa</th>
                <th className="px-4 py-2 font-medium">Filas</th>
                <th className="px-4 py-2 font-medium">Status</th>
                <th className="px-4 py-2 font-medium">Conversas agora</th>
                {gestor && <th className="px-4 py-2" />}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {equipe.data?.map((a) => (
                <LinhaPessoa key={a.id} pessoa={a} gestor={gestor} aoEditar={() => setEditandoPessoa(a)} />
              ))}
            </tbody>
          </table>
        </div>
      </Cartao>

      {editandoFila && <ModalFila fila={editandoFila === 'nova' ? null : editandoFila} aoFechar={() => setEditandoFila(null)} />}
      {editandoPessoa && (
        <ModalPessoa pessoa={editandoPessoa === 'nova' ? null : editandoPessoa} filas={filas.data ?? []} aoFechar={() => setEditandoPessoa(null)} />
      )}
    </div>
  )
}

function Numero({ valor, rotulo, alerta }: { valor: number; rotulo: string; alerta?: boolean }) {
  return (
    <div className={`rounded-lg py-1.5 ${alerta ? 'bg-red-50' : 'bg-slate-50'}`}>
      <div className={`text-lg font-semibold ${alerta ? 'text-red-700' : 'text-slate-800'}`}>{valor}</div>
      <div className="text-[10px] text-slate-500">{rotulo}</div>
    </div>
  )
}

function LinhaPessoa({ pessoa: a, gestor, aoEditar }: { pessoa: Atendente; gestor: boolean; aoEditar: () => void }) {
  const queryClient = useQueryClient()
  const mudar = useMutation({
    mutationFn: (s: StatusAtendente) => api.statusAtendente(a.id, s),
    onSuccess: () => {
      for (const chave of ['equipe', 'filas', 'eu', 'conversas', 'contagem']) queryClient.invalidateQueries({ queryKey: [chave] })
    },
  })
  const cheio = a.carga >= a.limiteConversas
  return (
    <tr className={a.ativo ? '' : 'opacity-50'}>
      <td className="px-4 py-2.5">
        <div className="flex items-center gap-2.5">
          <Avatar id={a.id} nome={a.nome} status={a.status} />
          <div>
            <div className="font-medium">
              {a.nome}
              {a.papel === 'GESTOR' && <span className="ml-1.5 rounded bg-violet-100 px-1 text-[10px] font-semibold text-violet-700">gestor(a)</span>}
              {!a.ativo && <span className="ml-1.5 text-[10px] text-slate-500">(desativado)</span>}
            </div>
            <div className="text-xs text-slate-500">{a.email}</div>
          </div>
        </div>
      </td>
      <td className="px-4 py-2.5">
        <div className="flex flex-wrap gap-1">
          {a.filas.map((f) => (
            <ChipFila key={f.id} fila={f} pequeno />
          ))}
        </div>
      </td>
      <td className="px-4 py-2.5">
        {gestor && a.ativo ? (
          <select
            value={a.status}
            onChange={(e) => mudar.mutate(e.target.value as StatusAtendente)}
            className="rounded-md border border-slate-200 px-2 py-1 text-xs"
            aria-label={`Status de ${a.nome}`}
          >
            {(['ONLINE', 'PAUSA', 'OFFLINE'] as StatusAtendente[]).map((s) => (
              <option key={s} value={s}>
                {ROTULO_STATUS_ATENDENTE[s]}
              </option>
            ))}
          </select>
        ) : (
          <span className="inline-flex items-center gap-1.5 text-xs">
            <span className={`h-2 w-2 rounded-full ${PONTO_STATUS[a.status]}`} />
            {ROTULO_STATUS_ATENDENTE[a.status]}
          </span>
        )}
      </td>
      <td className="px-4 py-2.5">
        <div className="flex items-center gap-2">
          <div className="h-1.5 w-20 overflow-hidden rounded-full bg-slate-100">
            <div className={`h-full rounded-full ${cheio ? 'bg-red-500' : 'bg-emerald-500'}`} style={{ width: `${Math.min(100, (a.carga / a.limiteConversas) * 100)}%` }} />
          </div>
          <span className={`text-xs ${cheio ? 'font-semibold text-red-600' : 'text-slate-600'}`}>
            {a.carga} de {a.limiteConversas}
          </span>
        </div>
      </td>
      {gestor && (
        <td className="px-4 py-2.5 text-right">
          <button onClick={aoEditar} className="text-xs font-medium text-zap-verde hover:underline">
            Editar
          </button>
        </td>
      )}
    </tr>
  )
}

function SeletorCor({ valor, onChange }: { valor: Cor; onChange: (c: Cor) => void }) {
  return (
    <div className="flex gap-1.5">
      {CORES.map((c) => (
        <button
          key={c}
          type="button"
          onClick={() => onChange(c)}
          aria-label={c}
          className={`h-6 w-6 rounded-full ${COR[c].ponto} ${valor === c ? 'ring-2 ring-slate-800 ring-offset-2' : ''}`}
        />
      ))}
    </div>
  )
}

const campo = 'mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-zap-verde'

function ModalFila({ fila, aoFechar }: { fila: Fila | null; aoFechar: () => void }) {
  const queryClient = useQueryClient()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const [form, setForm] = useState({
    nome: fila?.nome ?? '',
    descricao: fila?.descricao ?? '',
    cor: fila?.cor ?? ('azul' as Cor),
    interesses: fila?.interesses ?? [],
    padrao: fila?.padrao ?? false,
    ativa: fila?.ativa ?? true,
  })
  const pronto = () => {
    queryClient.invalidateQueries({ queryKey: ['filas'] })
    queryClient.invalidateQueries({ queryKey: ['equipe'] })
    aoFechar()
  }
  const salvar = useMutation({ mutationFn: () => api.salvarFila({ id: fila?.id, ...form }), onSuccess: pronto })
  const apagar = useMutation({ mutationFn: () => api.removerFila(fila!.id), onSuccess: pronto })
  const erro = salvar.error ?? apagar.error

  return (
    <Modal
      titulo={fila ? `Editar fila ${fila.nome}` : 'Nova fila'}
      aoFechar={aoFechar}
      rodape={
        <>
          {fila && !fila.padrao && (
            <span className="mr-auto">
              <Botao tipo="discreto" onClick={() => apagar.mutate()} carregando={apagar.isPending}>Apagar fila</Botao>
            </span>
          )}
          <Botao onClick={aoFechar}>Cancelar</Botao>
          <Botao tipo="principal" onClick={() => salvar.mutate()} carregando={salvar.isPending} desativado={!form.nome.trim()}>
            Salvar
          </Botao>
        </>
      }
    >
      <div className="space-y-4">
        <label className="block text-sm font-medium text-slate-700">
          Nome
          <input value={form.nome} onChange={(e) => setForm({ ...form, nome: e.target.value })} className={campo} placeholder="Ex.: Convênios" />
        </label>
        <label className="block text-sm font-medium text-slate-700">
          Descrição
          <input value={form.descricao} onChange={(e) => setForm({ ...form, descricao: e.target.value })} className={campo} />
        </label>
        <div className="text-sm font-medium text-slate-700">
          Cor
          <div className="mt-1.5"><SeletorCor valor={form.cor} onChange={(cor) => setForm({ ...form, cor })} /></div>
        </div>
        <div>
          <div className="text-sm font-medium text-slate-700">O que cai nesta fila</div>
          <p className="text-xs text-slate-500">Quando o paciente escolhe uma destas opções e pede atendimento, a conversa vem para cá.</p>
          <div className="mt-2 grid grid-cols-2 gap-1.5">
            {Object.entries(config.data?.interesses ?? {}).map(([codigo, rotulo]) => (
              <label key={codigo} className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  className="accent-zap-verde"
                  checked={form.interesses.includes(codigo)}
                  onChange={(e) =>
                    setForm({ ...form, interesses: e.target.checked ? [...form.interesses, codigo] : form.interesses.filter((i) => i !== codigo) })
                  }
                />
                {rotulo}
              </label>
            ))}
          </div>
        </div>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" className="accent-zap-verde" checked={form.padrao} disabled={fila?.padrao} onChange={(e) => setForm({ ...form, padrao: e.target.checked })} />
          Fila padrão (recebe o que não tem fila definida)
        </label>
        {fila && !fila.padrao && (
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" className="accent-zap-verde" checked={form.ativa} onChange={(e) => setForm({ ...form, ativa: e.target.checked })} />
            Fila ativa
          </label>
        )}
        {erro && <p className="text-sm text-red-600">{erro.message}</p>}
      </div>
    </Modal>
  )
}

function ModalPessoa({ pessoa, filas, aoFechar }: { pessoa: Atendente | null; filas: Fila[]; aoFechar: () => void }) {
  const queryClient = useQueryClient()
  const [form, setForm] = useState({
    nome: pessoa?.nome ?? '',
    email: pessoa?.email ?? '',
    papel: pessoa?.papel ?? ('ATENDENTE' as Papel),
    limiteConversas: pessoa?.limiteConversas ?? 5,
    filas: pessoa?.filas.map((f) => f.id) ?? [],
    senha: '',
    ativo: pessoa?.ativo ?? true,
  })
  const salvar = useMutation({
    mutationFn: () => api.salvarAtendente({ id: pessoa?.id, ...form, senha: form.senha || undefined }),
    onSuccess: () => {
      for (const chave of ['equipe', 'filas', 'eu']) queryClient.invalidateQueries({ queryKey: [chave] })
      aoFechar()
    },
  })
  return (
    <Modal
      titulo={pessoa ? `Editar ${pessoa.nome}` : 'Adicionar pessoa'}
      aoFechar={aoFechar}
      rodape={
        <>
          <Botao onClick={aoFechar}>Cancelar</Botao>
          <Botao tipo="principal" onClick={() => salvar.mutate()} carregando={salvar.isPending}>
            Salvar
          </Botao>
        </>
      }
    >
      <div className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-2">
          <label className="block text-sm font-medium text-slate-700">
            Nome
            <input value={form.nome} onChange={(e) => setForm({ ...form, nome: e.target.value })} className={campo} />
          </label>
          <label className="block text-sm font-medium text-slate-700">
            E-mail de acesso
            <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className={campo} />
          </label>
          <label className="block text-sm font-medium text-slate-700">
            Papel
            <select value={form.papel} onChange={(e) => setForm({ ...form, papel: e.target.value as Papel })} className={campo}>
              <option value="ATENDENTE">Atendente: atende as filas dele(a)</option>
              <option value="GESTOR">Gestor(a): vê tudo e configura</option>
            </select>
          </label>
          <label className="block text-sm font-medium text-slate-700">
            Conversas ao mesmo tempo
            <input
              type="number"
              min={1}
              max={30}
              value={form.limiteConversas}
              onChange={(e) => setForm({ ...form, limiteConversas: Number(e.target.value) })}
              className={campo}
            />
          </label>
        </div>
        <div>
          <div className="text-sm font-medium text-slate-700">Filas que atende</div>
          <div className="mt-2 flex flex-wrap gap-2">
            {filas.map((f) => {
              const marcada = form.filas.includes(f.id)
              return (
                <button
                  key={f.id}
                  type="button"
                  onClick={() => setForm({ ...form, filas: marcada ? form.filas.filter((x) => x !== f.id) : [...form.filas, f.id] })}
                  className={`flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-sm ${
                    marcada ? 'border-zap-verde bg-emerald-50 font-medium' : 'border-slate-200 text-slate-600'
                  }`}
                >
                  <span className={`h-2 w-2 rounded-full ${COR[f.cor].ponto}`} />
                  {f.nome}
                </button>
              )
            })}
          </div>
        </div>
        <label className="block text-sm font-medium text-slate-700">
          {pessoa ? 'Nova senha' : 'Senha'}
          <input
            type="password"
            value={form.senha}
            onChange={(e) => setForm({ ...form, senha: e.target.value })}
            placeholder={pessoa ? 'Deixe em branco para manter' : 'Em branco: usa a senha inicial da clínica'}
            className={campo}
            autoComplete="new-password"
          />
        </label>
        {pessoa && (
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" className="accent-zap-verde" checked={form.ativo} onChange={(e) => setForm({ ...form, ativo: e.target.checked })} />
            Acesso ativo
          </label>
        )}
        {salvar.isError && <p className="text-sm text-red-600">{salvar.error.message}</p>}
      </div>
    </Modal>
  )
}
