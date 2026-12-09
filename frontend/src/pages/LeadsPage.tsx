import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type StatusLead } from '../lib/api'
import { Cartao } from '../components/Etiquetas'
import { COR_STATUS, dataHora, duracao, percentual, ROTULO_STATUS, telefone } from '../lib/formatar'

export function LeadsPage() {
  const queryClient = useQueryClient()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const metricas = useQuery({ queryKey: ['metricas'], queryFn: api.metricas })
  const leads = useQuery({ queryKey: ['leads'], queryFn: api.leads })
  const conversas = useQuery({
    queryKey: ['conversas', 'todas-e-encerradas'],
    queryFn: async () => [...(await api.conversas({ caixa: 'todas' })), ...(await api.conversas({ caixa: 'encerradas' }))],
  })
  const [filtro, setFiltro] = useState<StatusLead | ''>('')

  const conversaPorTelefone = useMemo(
    () => new Map((conversas.data ?? []).map((c) => [c.telefone, c.id])),
    [conversas.data],
  )

  const mudarStatus = useMutation({
    mutationFn: ({ id, status }: { id: number; status: StatusLead }) => api.atualizarLead(id, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leads'] })
      queryClient.invalidateQueries({ queryKey: ['metricas'] })
    },
  })

  const m = metricas.data
  const interesses = config.data?.interesses ?? {}
  const visiveis = (leads.data ?? []).filter((l) => !filtro || l.status === filtro)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold">Contatos</h1>
        <p className="text-sm text-slate-500">Todo cliente que escreve no WhatsApp vira um contato, com telefone e o que procura. Acompanhe quem virou cliente.</p>
      </div>

      {m && (
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
          <Indicador rotulo="Contatos" valor={m.totalLeads} detalhe={`${m.leadsHoje} hoje`} />
          <Indicador
            rotulo="Conversão"
            valor={percentual(m.taxaConversao)}
            detalhe={`${m.leadsPorStatus.CONVERTIDO} convertidos`}
          />
          <Indicador
            rotulo="Resolvidas só pela IA"
            valor={percentual(m.taxaResolucaoIa)}
            detalhe={`${m.resolvidasPelaIa} de ${m.totalConversas} conversas`}
          />
          <Indicador
            rotulo="Espera média na fila"
            valor={m.tempoMedioEsperaSegundos === null ? '—' : duracao(m.tempoMedioEsperaSegundos)}
            detalhe="até um atendente assumir"
          />
          <Indicador rotulo="Na fila agora" valor={m.naFilaAgora} detalhe={`${m.emAtendimentoAgora} em atendimento`} />
          <Indicador
            rotulo="Transferências"
            valor={m.transferenciasPorMotivo.CLIENTE_PEDIU_HUMANO + m.transferenciasPorMotivo.IA_SEM_RESPOSTA}
            detalhe={`${m.transferenciasPorMotivo.CLIENTE_PEDIU_HUMANO} pedidas · ${m.transferenciasPorMotivo.IA_SEM_RESPOSTA} por dúvida da IA`}
          />
        </div>
      )}

      {m && (
        <div className="grid gap-4 lg:grid-cols-2">
          <Cartao titulo="Novos contatos por dia (últimos 7 dias)">
            <BarrasVerticais
              dados={m.leadsPorDia.map((d) => ({
                rotulo: new Date(`${d.dia}T12:00:00`).toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit' }),
                valor: d.leads,
              }))}
            />
          </Cartao>
          <Cartao titulo="O que os clientes procuram">
            <BarrasHorizontais dados={m.leadsPorInteresse.map((i) => ({ rotulo: i.rotulo, valor: i.leads }))} />
          </Cartao>
        </div>
      )}

      <Cartao
        titulo={`Lista de contatos (${visiveis.length})`}
        acao={
          <select
            value={filtro}
            onChange={(e) => setFiltro(e.target.value as StatusLead | '')}
            className="rounded-md border border-slate-200 px-2 py-1 text-sm"
            aria-label="Filtrar por status"
          >
            <option value="">Todos os status</option>
            {config.data?.statusLead.map((s) => (
              <option key={s} value={s}>
                {ROTULO_STATUS[s]}
              </option>
            ))}
          </select>
        }
      >
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs text-slate-500 uppercase">
              <tr>
                <th className="px-4 py-2 font-medium">Nome</th>
                <th className="px-4 py-2 font-medium">Telefone</th>
                <th className="px-4 py-2 font-medium">Interesse</th>
                <th className="px-4 py-2 font-medium">Status</th>
                <th className="px-4 py-2 font-medium">Chegou em</th>
                <th className="px-4 py-2 font-medium">Anotações</th>
                <th className="px-4 py-2" />
              </tr>
            </thead>
            <tbody>
              {visiveis.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-6 text-center text-slate-500">
                    Nenhum lead ainda. Converse pelo <Link to="/simulador" className="text-zap-verde underline">simulador</Link>.
                  </td>
                </tr>
              )}
              {visiveis.map((l) => (
                <tr key={l.id} className="border-t border-slate-100">
                  <td className="px-4 py-2 font-medium">{l.nome ?? <span className="text-slate-400">Sem nome</span>}</td>
                  <td className="px-4 py-2 whitespace-nowrap text-slate-600">{telefone(l.telefone)}</td>
                  <td className="px-4 py-2">{l.interesse ? interesses[l.interesse] : <span className="text-slate-400">—</span>}</td>
                  <td className="px-4 py-2">
                    <div className="flex items-center gap-2">
                      <select
                        value={l.status}
                        onChange={(e) => mudarStatus.mutate({ id: l.id, status: e.target.value as StatusLead })}
                        className={`rounded-full border-0 px-2 py-0.5 text-xs font-medium ${COR_STATUS[l.status]}`}
                        aria-label={`Mudar status de ${l.nome ?? l.telefone}`}
                      >
                        {config.data?.statusLead.map((s) => (
                          <option key={s} value={s}>
                            {ROTULO_STATUS[s]}
                          </option>
                        ))}
                      </select>
                    </div>
                  </td>
                  <td className="px-4 py-2 whitespace-nowrap text-slate-600">{dataHora(l.criadoEm)}</td>
                  <td className="max-w-[240px] truncate px-4 py-2 text-slate-600" title={l.observacao ?? ''}>
                    {l.observacao}
                  </td>
                  <td className="px-4 py-2 text-right">
                    {conversaPorTelefone.has(l.telefone) && (
                      <Link to={`/atendimento/${conversaPorTelefone.get(l.telefone)}`} className="text-zap-verde underline">
                        Conversa
                      </Link>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Cartao>
    </div>
  )
}

function Indicador({ rotulo, valor, detalhe }: { rotulo: string; valor: string | number; detalhe: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-sm">
      <div className="text-xs text-slate-500">{rotulo}</div>
      <div className="text-2xl font-semibold tabular-nums">{valor}</div>
      <div className="truncate text-xs text-slate-500" title={detalhe}>
        {detalhe}
      </div>
    </div>
  )
}

type Ponto = { rotulo: string; valor: number }

/** Barras de uma só cor (é uma série só: não precisa de legenda). Passe o mouse para ver o valor. */
function BarrasVerticais({ dados }: { dados: Ponto[] }) {
  const maximo = Math.max(1, ...dados.map((d) => d.valor))
  return (
    <div className="flex h-48 items-end gap-2 px-4 pt-4 pb-3">
      {dados.map((d) => (
        <div key={d.rotulo} className="group flex h-full flex-1 flex-col items-center justify-end gap-1">
          <span className="text-xs font-medium text-slate-600 tabular-nums">{d.valor || ''}</span>
          <div
            className="w-full max-w-10 rounded-t bg-zap-verde transition group-hover:bg-zap-verde-escuro"
            style={{ height: `${(d.valor / maximo) * 100}%`, minHeight: d.valor ? 4 : 1 }}
            title={`${d.rotulo}: ${d.valor} lead(s)`}
          />
          <span className="text-[11px] whitespace-nowrap text-slate-500">{d.rotulo}</span>
        </div>
      ))}
    </div>
  )
}

function BarrasHorizontais({ dados }: { dados: Ponto[] }) {
  const maximo = Math.max(1, ...dados.map((d) => d.valor))
  if (dados.length === 0) return <p className="p-4 text-sm text-slate-500">Sem dados ainda.</p>
  return (
    <ul className="space-y-2 p-4">
      {dados.map((d) => (
        <li key={d.rotulo} className="group grid grid-cols-[150px_1fr_2rem] items-center gap-2 text-sm" title={`${d.rotulo}: ${d.valor}`}>
          <span className="truncate text-slate-600">{d.rotulo}</span>
          <div className="h-3 rounded-r bg-slate-100">
            <div
              className="h-3 rounded-r bg-zap-verde transition group-hover:bg-zap-verde-escuro"
              style={{ width: `${(d.valor / maximo) * 100}%` }}
            />
          </div>
          <span className="text-right font-medium tabular-nums">{d.valor}</span>
        </li>
      ))}
    </ul>
  )
}
