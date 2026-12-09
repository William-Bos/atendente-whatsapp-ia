import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import { COR_ESTADO, ROTULO_ESTADO, duracao, hora, percentual } from '../lib/formatar'
import { useTesteCliente } from '../lib/testeCliente'
import { IconeSeta } from '../components/Icones'

const CHAVE_GUIA = 'guia-1-minuto-fechado'

/** Primeira tela: o resumo do atendimento em linguagem de dono de negócio. */
export function InicioPage() {
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const metricas = useQuery({ queryKey: ['metricas'], queryFn: api.metricas })
  const conversas = useQuery({ queryKey: ['conversas'], queryFn: api.conversas })
  const pendentes = useQuery({ queryKey: ['pendentes'], queryFn: api.pendentes })
  const [guiaAberto, setGuiaAberto] = useState(() => localStorage.getItem(CHAVE_GUIA) !== '1')

  const m = metricas.data
  const recentes = [...(conversas.data ?? [])]
    .sort((a, b) => (b.ultimaMensagemEm ?? '').localeCompare(a.ultimaMensagemEm ?? ''))
    .slice(0, 6)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Olá! 👋</h1>
        <p className="mt-1 max-w-2xl text-slate-600">
          Este é o atendimento da <strong>{config.data?.nomeLoja}</strong> no WhatsApp. A IA responde as dúvidas dos
          clientes 24 horas, anota cada contato e chama alguém do time quando precisa de uma pessoa.
        </p>
      </div>

      {guiaAberto && (
        <GuiaUmMinuto
          onFechar={() => {
            localStorage.setItem(CHAVE_GUIA, '1')
            setGuiaAberto(false)
          }}
        />
      )}

      {m && (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <Numero
            destaque={m.naFilaAgora > 0}
            titulo="Esperando um atendente"
            valor={m.naFilaAgora}
            detalhe={m.naFilaAgora ? 'Clientes na fila agora' : 'Ninguém esperando 🎉'}
            link={m.naFilaAgora ? { para: '/atendimento', texto: 'Atender agora' } : undefined}
          />
          <Numero
            titulo="Resolvidas só pela IA"
            valor={percentual(m.taxaResolucaoIa)}
            detalhe={`${m.resolvidasPelaIa} de ${m.totalConversas} conversas, sem ninguém do time`}
          />
          <Numero titulo="Novos contatos" valor={m.totalLeads} detalhe={`${m.leadsHoje} hoje · todos com telefone e interesse`} link={{ para: '/leads', texto: 'Ver contatos' }} />
          <Numero
            titulo="Viraram clientes"
            valor={m.leadsPorStatus.CONVERTIDO}
            detalhe={`${percentual(m.taxaConversao)} dos contatos · espera média ${m.tempoMedioEsperaSegundos === null ? '—' : duracao(m.tempoMedioEsperaSegundos)}`}
          />
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1fr_380px]">
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
            <h2 className="font-semibold">Últimas conversas</h2>
            <Link to="/atendimento" className="text-sm text-zap-verde hover:underline">Ver todas</Link>
          </div>
          <ul className="divide-y divide-slate-100">
            {recentes.map((c) => (
              <li key={c.id}>
                <Link to={`/atendimento/${c.id}`} className="flex items-center gap-3 px-5 py-3 hover:bg-slate-50">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-slate-200 text-sm font-semibold text-slate-600">
                    {(c.lead.nome ?? '?').charAt(0)}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block font-medium">{c.lead.nome ?? 'Cliente sem nome'}</span>
                    <span className="block truncate text-sm text-slate-500">{c.ultimaMensagem}</span>
                  </span>
                  <span className="shrink-0 text-right">
                    <span className={`block rounded-full px-2 py-0.5 text-xs ${COR_ESTADO[c.estado]}`}>{ROTULO_ESTADO[c.estado]}</span>
                    {c.ultimaMensagemEm && <span className="mt-0.5 block text-xs text-slate-400">{hora(c.ultimaMensagemEm)}</span>}
                  </span>
                </Link>
              </li>
            ))}
            {!recentes.length && <li className="px-5 py-6 text-sm text-slate-500">Nenhuma conversa ainda.</li>}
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
            {!pendentes.data?.length && <li className="px-5 py-4 text-sm text-slate-500">Nada pendente. A IA está dando conta. ✅</li>}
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
  )
}

function GuiaUmMinuto({ onFechar }: { onFechar: () => void }) {
  const teste = useTesteCliente()
  const passos = [
    {
      titulo: 'Seja o cliente',
      texto: 'Abra o celular de teste e pergunte algo, como o prazo ou a forma de pagamento. A IA responde na hora.',
      acao: <button onClick={teste.abrir} className="font-medium text-zap-verde hover:underline">Abrir o celular →</button>,
    },
    {
      titulo: 'Peça uma pessoa',
      texto: 'Escreva “quero falar com um atendente”. A conversa entra na fila do painel, com o histórico.',
      acao: <Link to="/atendimento" className="font-medium text-zap-verde hover:underline">Ver a fila →</Link>,
    },
    {
      titulo: 'Atenda pelo painel',
      texto: 'Em Conversas, assuma o atendimento, responda e devolva para a IA quando terminar.',
      acao: null,
    },
  ]
  return (
    <section className="relative rounded-xl border border-emerald-200 bg-gradient-to-br from-emerald-50 to-white p-5">
      <button onClick={onFechar} className="absolute top-3 right-3 text-sm text-slate-400 hover:text-slate-700">
        Fechar guia
      </button>
      <h2 className="font-semibold text-emerald-950">Teste em 1 minuto</h2>
      <ol className="mt-3 grid gap-4 md:grid-cols-3">
        {passos.map((p, i) => (
          <li key={p.titulo} className="flex gap-3">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-zap-verde text-sm font-bold text-white">
              {i + 1}
            </span>
            <div className="space-y-1 text-sm">
              <div className="font-medium text-slate-800">{p.titulo}</div>
              <p className="text-slate-600">{p.texto}</p>
              {p.acao}
            </div>
          </li>
        ))}
      </ol>
    </section>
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
