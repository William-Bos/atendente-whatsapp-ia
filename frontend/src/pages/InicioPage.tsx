import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import { useSessao } from '../lib/sessao'
import { useAgora } from '../lib/agora'
import { COR, duracao, hora, iniciais, percentual, ROTULO_STATUS_ATENDENTE } from '../lib/formatar'
import { Avatar, ChipFila } from '../components/Etiquetas'
import { IconeSeta } from '../components/Icones'

/** Primeira tela: como está o atendimento agora (filas, equipe) e como foi a semana. */
export function InicioPage() {
  const { usuario } = useSessao()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const metricas = useQuery({ queryKey: ['metricas'], queryFn: api.metricas })
  const filas = useQuery({ queryKey: ['filas'], queryFn: api.filas })
  const equipe = useQuery({ queryKey: ['equipe'], queryFn: api.equipe })
  const minhas = useQuery({ queryKey: ['conversas', { caixa: 'minhas' }], queryFn: () => api.conversas({ caixa: 'minhas' }) })
  const pendentes = useQuery({ queryKey: ['pendentes'], queryFn: api.pendentes })
  const agora = useAgora(15000)

  const m = metricas.data
  const esperando = filas.data?.reduce((t, f) => t + f.aguardando, 0) ?? 0
  const disponiveis = equipe.data?.filter((a) => a.ativo && a.status === 'ONLINE').length ?? 0
  const primeiroNome = usuario?.nome.replace(/^Dra?\.\s+/, '').split(' ')[0]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Olá, {primeiroNome}!</h1>
        <p className="mt-1 text-slate-600">
          Atendimento da <strong>{config.data?.nomeLoja}</strong> no WhatsApp agora.
        </p>
      </div>

      {m && (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <Numero
            destaque={esperando > 0}
            titulo="Esperando atendimento"
            valor={esperando}
            detalhe={esperando ? 'Pacientes nas filas agora' : 'Ninguém esperando 🎉'}
            link={esperando ? { para: '/atendimento?caixa=fila', texto: 'Ver a fila' } : undefined}
          />
          <Numero
            titulo="Em atendimento"
            valor={m.emAtendimentoAgora}
            detalhe={`${disponiveis} pessoa(s) disponível(is) na equipe`}
            link={{ para: '/equipe', texto: 'Ver equipe' }}
          />
          <Numero
            titulo="Resolvidas pela IA"
            valor={percentual(m.taxaResolucaoIa)}
            detalhe={`${m.resolvidasPelaIa} de ${m.totalConversas} conversas sem precisar da equipe`}
          />
          <Numero
            titulo="Espera média"
            valor={m.tempoMedioEsperaSegundos === null ? '—' : duracao(m.tempoMedioEsperaSegundos)}
            detalhe="Da fila até alguém atender"
          />
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
        <div className="space-y-6">
          <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
              <h2 className="font-semibold">Filas agora</h2>
              <Link to="/equipe" className="text-sm text-zap-verde hover:underline">Equipe e filas</Link>
            </div>
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-slate-500">
                <tr>
                  <th className="px-5 py-2 font-medium">Fila</th>
                  <th className="px-3 py-2 text-center font-medium">Esperando</th>
                  <th className="px-3 py-2 text-center font-medium">Em atendimento</th>
                  <th className="px-3 py-2 text-center font-medium">Disponíveis</th>
                  <th className="px-5 py-2 text-right font-medium">Maior espera</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filas.data?.filter((f) => f.ativa).map((f) => {
                  const espera = f.esperaMaisAntiga ? (agora - new Date(f.esperaMaisAntiga).getTime()) / 1000 : null
                  return (
                    <tr key={f.id}>
                      <td className="px-5 py-2.5">
                        <Link to={`/atendimento?caixa=todas&fila=${f.id}`} className="flex items-center gap-2 font-medium hover:underline">
                          <span className={`h-2.5 w-2.5 rounded-full ${COR[f.cor].ponto}`} />
                          {f.nome}
                        </Link>
                      </td>
                      <td className={`px-3 py-2.5 text-center font-semibold ${f.aguardando ? 'text-amber-700' : 'text-slate-400'}`}>{f.aguardando}</td>
                      <td className="px-3 py-2.5 text-center">{f.emAtendimento}</td>
                      <td className={`px-3 py-2.5 text-center ${f.online === 0 && f.aguardando ? 'font-semibold text-red-600' : ''}`}>{f.online}</td>
                      <td className={`px-5 py-2.5 text-right ${espera && espera > 300 ? 'font-semibold text-red-600' : 'text-slate-500'}`}>
                        {espera === null ? '—' : duracao(espera)}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
              <h2 className="font-semibold">Suas conversas</h2>
              <Link to="/atendimento" className="text-sm text-zap-verde hover:underline">Abrir caixa de entrada</Link>
            </div>
            <ul className="divide-y divide-slate-100">
              {minhas.data?.slice(0, 6).map((c) => (
                <li key={c.id}>
                  <Link to={`/atendimento/${c.id}`} className="flex items-center gap-3 px-5 py-3 hover:bg-slate-50">
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-slate-200 text-xs font-semibold text-slate-600">
                      {iniciais(c.lead.nome ?? '?')}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block font-medium">{c.lead.nome ?? 'Paciente sem nome'}</span>
                      <span className="block truncate text-sm text-slate-500">{c.ultimaMensagem?.replace(/[*_~]/g, '')}</span>
                    </span>
                    <span className="shrink-0 text-right">
                      {c.fila && <ChipFila fila={c.fila} pequeno />}
                      {c.ultimaMensagemEm && <span className="mt-0.5 block text-xs text-slate-400">{hora(c.ultimaMensagemEm)}</span>}
                    </span>
                  </Link>
                </li>
              ))}
              {!minhas.data?.length && (
                <li className="px-5 py-6 text-sm text-slate-500">
                  {usuario?.status === 'ONLINE'
                    ? 'Nenhuma conversa com você agora.'
                    : 'Você está fora do ar. Fique “Disponível” no menu (embaixo, à esquerda) para receber conversas.'}
                </li>
              )}
            </ul>
          </section>
        </div>

        <div className="space-y-6">
          <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
            <div className="border-b border-slate-100 px-5 py-3">
              <h2 className="font-semibold">Equipe</h2>
            </div>
            <ul className="divide-y divide-slate-100">
              {equipe.data?.filter((a) => a.ativo).map((a) => (
                <li key={a.id} className="flex items-center gap-3 px-5 py-2.5 text-sm">
                  <Avatar id={a.id} nome={a.nome} status={a.status} />
                  <span className="min-w-0 flex-1">
                    <span className="block font-medium">{a.nome}</span>
                    <span className="block text-xs text-slate-500">{ROTULO_STATUS_ATENDENTE[a.status]}</span>
                  </span>
                  <span className={`text-xs ${a.carga >= a.limiteConversas ? 'font-semibold text-red-600' : 'text-slate-500'}`}>
                    {a.carga}/{a.limiteConversas}
                  </span>
                </li>
              ))}
            </ul>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
            <div className="border-b border-slate-100 px-5 py-3">
              <h2 className="font-semibold">A IA não soube responder</h2>
              <p className="text-sm text-slate-500">Ensine uma vez e ela passa a responder sozinha.</p>
            </div>
            <ul className="divide-y divide-slate-100">
              {(pendentes.data ?? []).slice(0, 4).map((p) => (
                <li key={p.id} className="px-5 py-2.5 text-sm">“{p.texto}”</li>
              ))}
              {!pendentes.data?.length && <li className="px-5 py-4 text-sm text-slate-500">Nada pendente. ✅</li>}
            </ul>
            {!!pendentes.data?.length && (
              <Link
                to="/conhecimento?aba=pendencias"
                className="flex items-center justify-center gap-1.5 border-t border-slate-100 px-5 py-3 text-sm font-medium text-zap-verde hover:bg-emerald-50"
              >
                Ensinar a IA ({pendentes.data.length}) <IconeSeta className="h-4 w-4" />
              </Link>
            )}
          </section>
        </div>
      </div>
    </div>
  )
}

function Numero({
  titulo,
  valor,
  detalhe,
  destaque,
  link,
}: {
  titulo: string
  valor: string | number
  detalhe: string
  destaque?: boolean
  link?: { para: string; texto: string }
}) {
  return (
    <div className={`rounded-xl border p-5 shadow-sm ${destaque ? 'border-amber-300 bg-amber-50' : 'border-slate-200 bg-white'}`}>
      <div className="text-sm text-slate-500">{titulo}</div>
      <div className="mt-1 text-3xl font-semibold tracking-tight">{valor}</div>
      <div className="mt-1 text-sm text-slate-500">{detalhe}</div>
      {link && (
        <Link to={link.para} className="mt-2 inline-block text-sm font-medium text-zap-verde hover:underline">
          {link.texto} →
        </Link>
      )}
    </div>
  )
}
