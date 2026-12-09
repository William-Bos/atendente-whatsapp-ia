import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api, type DesempenhoIa } from '../../lib/api'
import { percentual } from '../../lib/formatar'

// Paleta validada (CVD e contraste): IA resolveu x precisou da equipe
const COR_IA = '#0f9f6e'
const COR_EQUIPE = '#6366f1'

/** Ciclo de melhoria: o que a IA resolve sozinha, por que passa para a equipe e o que falta ensinar. */
export function AbaDesempenho() {
  const [dias, setDias] = useState(7)
  const dados = useQuery({ queryKey: ['desempenho-ia', dias], queryFn: () => api.desempenhoIa(dias) })
  const d = dados.data

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <p className="max-w-3xl text-sm text-slate-500">
          Quanto a assistente resolve sozinha e por que as conversas chegam à equipe. Cada pergunta sem resposta vira
          tarefa em “Sem resposta”, e a resposta que a equipe deu ao paciente já aparece como sugestão.
        </p>
        <div className="flex rounded-lg border border-slate-200 bg-white p-0.5 text-sm">
          {[7, 30].map((n) => (
            <button
              key={n}
              onClick={() => setDias(n)}
              className={`rounded-md px-3 py-1.5 font-medium ${dias === n ? 'bg-zap-verde text-white' : 'text-slate-600 hover:bg-slate-50'}`}
            >
              {n} dias
            </button>
          ))}
        </div>
      </div>

      {!d && <p className="text-sm text-slate-500">Carregando…</p>}
      {d && (
        <>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <Numero
              titulo="Resolvidas pela IA"
              valor={percentual(d.taxaResolucao)}
              detalhe={`${d.resolvidasPelaIa} de ${d.conversas} conversas sem ninguém da equipe`}
            />
            <Numero
              titulo="Respostas da memória"
              valor={d.respostasDaMemoria}
              detalhe={`de ${d.respostasIa} respostas · aprovadas antes, sem custo de IA`}
            />
            <Numero
              titulo="Acerto nas avaliações"
              valor={d.avaliacoes.taxaAcerto === null ? '—' : percentual(d.avaliacoes.taxaAcerto)}
              detalhe={`${d.avaliacoes.certas} 👍 · ${d.avaliacoes.erradas} 👎 da equipe`}
            />
            <Numero
              titulo="Consultas marcadas pela IA"
              valor={d.consultasPelaIa}
              detalhe={d.consultasTotal ? `de ${d.consultasTotal} marcadas no período` : 'nenhuma consulta no período'}
            />
          </div>

          <div className="grid gap-5 xl:grid-cols-[1.5fr_1fr]">
            <GraficoDias d={d} />
            <Motivos d={d} />
          </div>

          <div className="grid gap-5 lg:grid-cols-3">
            <Ensinar d={d} />
            <Lista
              titulo="Conteúdo mais usado"
              vazio="A IA ainda não usou a base neste período."
              itens={d.conteudosMaisUsados.map((c) => ({ nome: c.fonte.replace(/^(Pergunta frequente|Documento): /, ''), valor: c.usos }))}
            />
            <Lista
              titulo="Orientações publicadas"
              vazio="Nenhuma orientação publicada."
              itens={d.orientacoes.map((o) => ({ nome: o.titulo, valor: o.usos, extra: o.fila ? `→ ${o.fila}` : undefined }))}
              rodape="Usos contam quando a orientação mandou a conversa para uma fila ou foi junto na resposta da Groq."
            />
          </div>
        </>
      )}
    </div>
  )
}

function Numero({ titulo, valor, detalhe }: { titulo: string; valor: string | number; detalhe: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="text-sm text-slate-500">{titulo}</div>
      <div className="mt-1 text-2xl font-semibold tabular-nums">{valor}</div>
      <div className="text-xs text-slate-500">{detalhe}</div>
    </div>
  )
}

function GraficoDias({ d }: { d: DesempenhoIa }) {
  const [foco, setFoco] = useState<number | null>(null)
  const maximo = Math.max(1, ...d.porDia.map((p) => p.resolvidas + p.comEquipe))
  const altura = 150
  const rotulo = (iso: string) => new Date(`${iso}T12:00:00`).toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit' })
  const mostrarRotulo = (i: number) => d.porDia.length <= 10 || i % 5 === d.porDia.length % 5 - 1 || i === d.porDia.length - 1

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-semibold text-slate-700">Conversas por dia</h3>
        <div className="flex gap-4 text-xs text-slate-600">
          <Legenda cor={COR_IA} texto="Resolvidas pela IA" />
          <Legenda cor={COR_EQUIPE} texto="Precisaram da equipe" />
        </div>
      </div>
      <div className="relative">
        <div className="flex items-end gap-1.5 border-b border-slate-200" style={{ height: altura }} onMouseLeave={() => setFoco(null)}>
          {d.porDia.map((p, i) => {
            const total = p.resolvidas + p.comEquipe
            return (
              <div
                key={p.dia}
                className="relative flex h-full flex-1 flex-col justify-end"
                onMouseEnter={() => setFoco(i)}
                aria-label={`${rotulo(p.dia)}: ${p.resolvidas} resolvidas pela IA, ${p.comEquipe} com a equipe`}
              >
                {foco === i && <div className="absolute inset-x-0 top-0 bottom-0 -mx-0.5 rounded bg-slate-100" />}
                <div className="relative mx-auto flex w-full max-w-9 flex-col justify-end gap-[2px]">
                  {p.comEquipe > 0 && (
                    <div className="rounded-t" style={{ height: (p.comEquipe / maximo) * (altura - 8), background: COR_EQUIPE }} />
                  )}
                  {p.resolvidas > 0 && (
                    <div
                      className={p.comEquipe ? '' : 'rounded-t'}
                      style={{ height: (p.resolvidas / maximo) * (altura - 8), background: COR_IA }}
                    />
                  )}
                </div>
                {total === 0 && <div className="mx-auto h-px w-full max-w-9 bg-slate-200" />}
              </div>
            )
          })}
        </div>
        {foco !== null && (
          <div
            className="pointer-events-none absolute top-1 z-10 -translate-x-1/2 rounded-lg bg-slate-900 px-2.5 py-1.5 text-xs whitespace-nowrap text-white shadow"
            style={{ left: `${((foco + 0.5) / d.porDia.length) * 100}%` }}
          >
            <div className="font-semibold">{rotulo(d.porDia[foco].dia)}</div>
            <div>{d.porDia[foco].resolvidas} resolvidas pela IA</div>
            <div>{d.porDia[foco].comEquipe} com a equipe</div>
          </div>
        )}
        <div className="mt-1 flex gap-1.5 text-[11px] text-slate-500">
          {d.porDia.map((p, i) => (
            <div key={p.dia} className="flex-1 text-center">{mostrarRotulo(i) ? rotulo(p.dia) : ''}</div>
          ))}
        </div>
      </div>
    </section>
  )
}

function Legenda({ cor, texto }: { cor: string; texto: string }) {
  return (
    <span className="flex items-center gap-1.5">
      <span className="h-2.5 w-2.5 rounded-sm" style={{ background: cor }} />
      {texto}
    </span>
  )
}

function Motivos({ d }: { d: DesempenhoIa }) {
  const motivos = [
    { rotulo: 'Paciente pediu uma pessoa', valor: d.passaramParaEquipe.pacientePediu, dica: 'Normal: há quem prefira falar com gente.' },
    { rotulo: 'IA não soube responder', valor: d.passaramParaEquipe.iaNaoSoube, dica: 'Ensine em “Sem resposta” para cair.' },
    { rotulo: 'Orientação mandou para a fila', valor: d.passaramParaEquipe.orientacao, dica: 'Ex.: dor forte vai direto para a Urgência.' },
  ]
  const maximo = Math.max(1, ...motivos.map((m) => m.valor))
  const total = motivos.reduce((t, m) => t + m.valor, 0)
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="mb-3 text-sm font-semibold text-slate-700">
        Por que passou para a equipe <span className="font-normal text-slate-400">· {total} conversas</span>
      </h3>
      <ul className="space-y-3">
        {motivos.map((m) => (
          <li key={m.rotulo} className="text-sm">
            <div className="flex justify-between gap-2">
              <span className="text-slate-700">{m.rotulo}</span>
              <span className="font-semibold tabular-nums">{m.valor}</span>
            </div>
            <div className="mt-1 h-2 rounded-full bg-slate-100">
              <div className="h-2 rounded-full" style={{ width: `${(m.valor / maximo) * 100}%`, background: COR_EQUIPE }} />
            </div>
            <div className="mt-0.5 text-xs text-slate-500">{m.dica}</div>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Ensinar({ d }: { d: DesempenhoIa }) {
  const [, setParams] = useSearchParams()
  return (
    <section className="flex flex-col rounded-xl border border-amber-200 bg-amber-50 p-4 shadow-sm">
      <h3 className="text-sm font-semibold text-amber-950">O que falta ensinar</h3>
      <div className="mt-2 text-3xl font-semibold text-amber-950 tabular-nums">{d.semResposta}</div>
      <p className="text-sm text-amber-900">
        {d.semResposta === 1 ? 'pergunta' : 'perguntas'} sem resposta
        {d.comSugestao > 0 && <>, {d.comSugestao} já com a resposta que a equipe deu ao paciente</>}.
      </p>
      <button
        onClick={() => setParams({ aba: 'pendencias' })}
        className="mt-auto self-start pt-3 text-sm font-semibold text-amber-950 underline"
      >
        Revisar e ensinar a IA
      </button>
    </section>
  )
}

function Lista({ titulo, itens, vazio, rodape }: {
  titulo: string
  itens: { nome: string; valor: number; extra?: string }[]
  vazio: string
  rodape?: string
}) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="mb-2 text-sm font-semibold text-slate-700">{titulo}</h3>
      {itens.length === 0 && <p className="text-sm text-slate-400">{vazio}</p>}
      <ul className="divide-y divide-slate-100 text-sm">
        {itens.map((i) => (
          <li key={i.nome} className="flex items-center justify-between gap-3 py-1.5">
            <span className="min-w-0 truncate text-slate-700" title={i.nome}>
              {i.nome} {i.extra && <span className="text-xs text-slate-400">{i.extra}</span>}
            </span>
            <span className="shrink-0 font-semibold tabular-nums">{i.valor}</span>
          </li>
        ))}
      </ul>
      {rodape && <p className="mt-2 text-[11px] text-slate-400">{rodape}</p>}
    </section>
  )
}
