import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Agendamento, type StatusAgendamento } from '../lib/api'
import { hora, telefone } from '../lib/formatar'

const STATUS: Record<StatusAgendamento, { rotulo: string; classe: string }> = {
  AGENDADO: { rotulo: 'Agendada', classe: 'bg-sky-100 text-sky-800' },
  COMPARECEU: { rotulo: 'Compareceu', classe: 'bg-emerald-100 text-emerald-800' },
  FALTOU: { rotulo: 'Faltou', classe: 'bg-amber-100 text-amber-900' },
  CANCELADO: { rotulo: 'Cancelada', classe: 'bg-slate-100 text-slate-500 line-through' },
}

const diaChave = (iso: string) => new Date(iso).toLocaleDateString('pt-BR', { year: 'numeric', month: '2-digit', day: '2-digit' })
const diaTitulo = (iso: string) => {
  const d = new Date(iso)
  const hoje = new Date()
  const amanha = new Date(hoje.getTime() + 864e5)
  const base = d.toLocaleDateString('pt-BR', { weekday: 'long', day: '2-digit', month: '2-digit' })
  if (diaChave(iso) === diaChave(hoje.toISOString())) return `Hoje · ${base}`
  if (diaChave(iso) === diaChave(amanha.toISOString())) return `Amanhã · ${base}`
  return base.charAt(0).toUpperCase() + base.slice(1)
}

/** Consultas marcadas pela IA no WhatsApp ou pela equipe no painel. */
export function AgendaPage() {
  const [periodo, setPeriodo] = useState<'proximos' | 'passados'>('proximos')
  const agenda = useQuery({
    queryKey: ['agenda', periodo],
    queryFn: () => (periodo === 'proximos' ? api.agenda(14, 0) : api.agenda(0, 14)),
  })
  const agora = Date.now()
  const lista = (agenda.data ?? []).filter((a) =>
    periodo === 'proximos' ? new Date(a.inicio).getTime() >= agora - 36e5 : new Date(a.inicio).getTime() < agora,
  )
  if (periodo === 'passados') lista.reverse()

  const dias = new Map<string, Agendamento[]>()
  for (const a of lista) dias.set(diaChave(a.inicio), [...(dias.get(diaChave(a.inicio)) ?? []), a])

  const ativas = lista.filter((a) => a.status !== 'CANCELADO')
  const pelaIa = ativas.filter((a) => a.criadoPor === 'Assistente virtual').length
  const faltas = lista.filter((a) => a.status === 'FALTOU').length
  const vieram = lista.filter((a) => a.status === 'COMPARECEU').length

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold">Agenda</h1>
          <p className="mt-1 text-sm text-slate-500">
            Avaliações marcadas pela assistente no WhatsApp e pela equipe no painel. Um horário nunca é marcado duas vezes.
          </p>
        </div>
        <div className="flex rounded-lg border border-slate-200 bg-white p-0.5 text-sm">
          {(['proximos', 'passados'] as const).map((p) => (
            <button
              key={p}
              onClick={() => setPeriodo(p)}
              className={`rounded-md px-3 py-1.5 font-medium ${periodo === p ? 'bg-zap-verde text-white' : 'text-slate-600 hover:bg-slate-50'}`}
            >
              {p === 'proximos' ? 'Próximas 2 semanas' : 'Últimas 2 semanas'}
            </button>
          ))}
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        <Resumo titulo="Consultas" valor={ativas.length} detalhe={periodo === 'proximos' ? 'marcadas' : 'no período'} />
        <Resumo titulo="Marcadas pela IA" valor={pelaIa} detalhe={ativas.length ? `${Math.round((pelaIa / ativas.length) * 100)}% sem ninguém da equipe` : '—'} />
        {periodo === 'proximos' ? (
          <Resumo titulo="Hoje" valor={dias.get(diaChave(new Date().toISOString()))?.filter((a) => a.status !== 'CANCELADO').length ?? 0} detalhe="consultas no dia" />
        ) : (
          <Resumo titulo="Faltas" valor={faltas} detalhe={vieram + faltas ? `${Math.round((faltas / (vieram + faltas)) * 100)}% de quem tinha horário` : '—'} />
        )}
      </div>

      {agenda.isLoading && <p className="text-sm text-slate-500">Carregando…</p>}
      {!agenda.isLoading && lista.length === 0 && (
        <p className="rounded-xl border border-dashed border-slate-300 bg-white p-6 text-center text-sm text-slate-500">
          Nenhuma consulta neste período.
        </p>
      )}

      {[...dias.entries()].map(([chave, itens]) => (
        <section key={chave} className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <h2 className="border-b border-slate-100 bg-slate-50 px-4 py-2 text-sm font-semibold text-slate-700">
            {diaTitulo(itens[0].inicio)} <span className="font-normal text-slate-400">· {itens.length} {itens.length === 1 ? 'consulta' : 'consultas'}</span>
          </h2>
          <ul className="divide-y divide-slate-100">
            {itens.map((a) => <Linha key={a.id} a={a} />)}
          </ul>
        </section>
      ))}
    </div>
  )
}

function Resumo({ titulo, valor, detalhe }: { titulo: string; valor: number | string; detalhe: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="text-sm text-slate-500">{titulo}</div>
      <div className="mt-1 text-2xl font-semibold">{valor}</div>
      <div className="text-xs text-slate-500">{detalhe}</div>
    </div>
  )
}

function Linha({ a }: { a: Agendamento }) {
  const queryClient = useQueryClient()
  const mudar = useMutation({
    mutationFn: (status: StatusAgendamento) => api.statusConsulta(a.id, status),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['agenda'] }),
  })
  const passou = new Date(a.inicio).getTime() < Date.now()
  const s = STATUS[a.status]
  const pelaIa = a.criadoPor === 'Assistente virtual'

  return (
    <li className="flex flex-wrap items-center gap-x-4 gap-y-2 px-4 py-3 text-sm">
      <div className="w-14 text-base font-semibold text-slate-800 tabular-nums">{hora(a.inicio)}</div>
      <div className="min-w-[180px] flex-1">
        <div className="font-medium text-slate-800">{a.lead.nome ?? telefone(a.lead.telefone)}</div>
        <div className="text-xs text-slate-500">
          {a.servico} · {telefone(a.lead.telefone)}
        </div>
      </div>
      <div className="w-44 text-xs text-slate-500">
        {pelaIa ? '🤖 Marcada pela IA no WhatsApp' : `👤 Marcada por ${a.criadoPor}`}
      </div>
      <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${s.classe}`}>{s.rotulo}</span>
      <div className="ml-auto flex shrink-0 justify-end gap-2 text-xs">
        {a.status === 'AGENDADO' && passou && (
          <>
            <button onClick={() => mudar.mutate('COMPARECEU')} className="rounded-md border border-emerald-200 px-2 py-1 text-emerald-800 hover:bg-emerald-50">
              Compareceu
            </button>
            <button onClick={() => mudar.mutate('FALTOU')} className="rounded-md border border-amber-200 px-2 py-1 text-amber-900 hover:bg-amber-50">
              Faltou
            </button>
          </>
        )}
        {a.status === 'AGENDADO' && !passou && (
          <button
            onClick={() => window.confirm(`Cancelar a consulta de ${a.lead.nome ?? 'paciente'}?`) && mudar.mutate('CANCELADO')}
            className="rounded-md px-2 py-1 text-slate-500 hover:bg-slate-100 hover:text-red-600"
          >
            Cancelar
          </button>
        )}
        {a.conversaId && (
          <Link to={`/atendimento/${a.conversaId}`} className="rounded-md px-2 py-1 text-zap-verde hover:bg-emerald-50">
            Conversa
          </Link>
        )}
      </div>
    </li>
  )
}
