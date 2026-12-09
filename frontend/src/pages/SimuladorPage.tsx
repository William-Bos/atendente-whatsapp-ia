import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api'
import { Celular } from '../components/Celular'
import { Cartao, EtiquetaEstado, EtiquetaStatus } from '../components/Etiquetas'
import { dataHora, hora, ROTULO_MOTIVO, telefone as formatarTelefone } from '../lib/formatar'

export function SimuladorPage() {
  const queryClient = useQueryClient()
  const [indice, setIndice] = useState(0)
  const [sugestao, setSugestao] = useState<{ texto: string; id: number } | null>(null)
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  // Clientes fictícios do modelo de negócio atual, cada um testando um caminho do atendimento
  const clientes = config.data?.clientesExemplo ?? []
  const ativo = clientes[indice] ?? { nome: '', telefone: '', roteiro: '', sugestoes: [] }
  const conversa = useQuery({
    queryKey: ['simulador', ativo.telefone],
    queryFn: () => api.conversaDoTelefone(ativo.telefone),
    enabled: !!ativo.telefone,
  })
  const recomecar = useMutation({
    mutationFn: () => api.recomecar(ativo.telefone),
    onSuccess: () => queryClient.invalidateQueries(),
  })

  // A linha do tempo vem do painel (o endpoint do simulador mostra só o que o paciente vê)
  const painel = useQuery({
    queryKey: ['conversa', conversa.data?.id],
    queryFn: () => api.conversa(conversa.data!.id),
    enabled: !!conversa.data?.id,
  })
  const c = conversa.data && painel.data ? painel.data : conversa.data
  const interesses = config.data?.interesses ?? {}

  return (
    <div className="grid gap-6 lg:grid-cols-[250px_380px_1fr]">
      <div className="space-y-3">
        <div>
          <h1 className="text-xl font-semibold">Simulador de WhatsApp</h1>
          <p className="text-sm text-slate-500">
            Teste o atendimento sem um número real: você escreve como o paciente e acompanha ao lado o que acontece. Abra{' '}
            <Link to="/atendimento" className="text-zap-verde underline">Conversas</Link> em outra aba para ver tudo chegar na hora.
          </p>
        </div>
        {clientes.map((cliente, i) => (
          <button
            key={cliente.telefone}
            onClick={() => setIndice(i)}
            className={`w-full rounded-xl border px-3 py-2.5 text-left transition ${
              cliente.telefone === ativo.telefone
                ? 'border-zap-verde bg-white shadow-sm ring-1 ring-zap-verde'
                : 'border-slate-200 bg-white/60 hover:bg-white'
            }`}
          >
            <div className="font-medium">{cliente.nome}</div>
            <div className="text-xs text-slate-500">
              {formatarTelefone(cliente.telefone)} · {cliente.roteiro}
            </div>
          </button>
        ))}
        <Cartao titulo="Sugestões para digitar">
          <div className="flex flex-wrap gap-1.5 p-3">
            {ativo.sugestoes.map((s) => (
              <button
                key={s}
                onClick={() => setSugestao({ texto: s, id: Date.now() })}
                className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs hover:border-zap-verde hover:bg-emerald-50"
              >
                {s}
              </button>
            ))}
          </div>
        </Cartao>
      </div>

      <div className="mx-auto w-full max-w-[380px]">
        <div className="h-[720px] overflow-hidden rounded-[2.2rem] border-[10px] border-slate-900 bg-slate-900 shadow-xl">
          <div className="h-full overflow-hidden rounded-[1.6rem] bg-white">
            {ativo.telefone && <Celular
              key={`${config.data?.modeloNegocio}-${ativo.telefone}`}
              telefone={ativo.telefone}
              nomeCliente={ativo.nome}
              nomeLoja={config.data?.nomeLoja ?? ''}
              textoSugerido={sugestao}
            />}
          </div>
        </div>
      </div>

      <div className="space-y-4">
        <Cartao
          titulo="Por trás da conversa"
          acao={
            c && (
              <button
                onClick={() => recomecar.mutate()}
                className="text-xs text-slate-500 underline hover:text-red-600"
              >
                Recomeçar do zero
              </button>
            )
          }
        >
          {!c ? (
            <p className="p-4 text-sm text-slate-500">
              Ainda não há conversa com {ativo.nome.split(' ')[0]}. Mande a primeira mensagem pelo celular.
            </p>
          ) : (
            <div className="grid gap-4 p-4 sm:grid-cols-2">
              <div className="space-y-1.5 text-sm">
                <div className="text-xs font-medium tracking-wide text-slate-400 uppercase">Conversa</div>
                <div className="flex items-center gap-2">
                  <EtiquetaEstado estado={c.estado} />
                  {c.posicaoFila && <span className="text-slate-600">{c.posicaoFila}º da fila</span>}
                  {c.atendente && <span className="text-slate-600">com {c.atendente.nome}</span>}
                  {c.fila && c.estado !== 'BOT' && <span className="text-slate-600">· fila {c.fila.nome}</span>}
                </div>
                {c.motivoFila && <div className="text-slate-600">Motivo: {ROTULO_MOTIVO[c.motivoFila]}</div>}
                <Link to={`/atendimento/${c.id}`} className="inline-block text-zap-verde underline">
                  Abrir no painel →
                </Link>
              </div>
              <div className="space-y-1.5 text-sm">
                <div className="text-xs font-medium tracking-wide text-slate-400 uppercase">Contato registrado</div>
                <div className="font-medium">{c.lead.nome ?? 'Sem nome'}</div>
                <div className="text-slate-600">
                  Interesse: {c.lead.interesse ? interesses[c.lead.interesse] : <em className="text-slate-400">não informado</em>}
                </div>
                <EtiquetaStatus status={c.lead.status} />
              </div>
            </div>
          )}
        </Cartao>

        {c && (
          <Cartao titulo="Linha do tempo da conversa">
            <ol className="space-y-2 p-4 text-sm">
              <li className="flex gap-3">
                <span className="w-12 shrink-0 text-xs text-slate-400">{hora(c.lead.criadoEm)}</span>
                <span>
                  Conversa começou com a <strong>IA</strong>
                </span>
              </li>
              {c.eventos.map((e) => (
                <li key={e.id} className="entrar flex gap-3">
                  <span className="w-12 shrink-0 text-xs text-slate-400" title={dataHora(e.criadoEm)}>
                    {hora(e.criadoEm)}
                  </span>
                  <span>
                    <EtiquetaEstado estado={e.de} /> → <EtiquetaEstado estado={e.para} />{' '}
                    <span className="text-slate-600">
                      {ROTULO_MOTIVO[e.motivo]}
                      {e.fila && e.para !== 'BOT' && ` · ${e.fila}`}
                      {(e.paraAtendente || e.atendente) && ` (${e.paraAtendente ?? e.atendente})`}
                    </span>
                  </span>
                </li>
              ))}
            </ol>
          </Cartao>
        )}

        <Cartao titulo="Como a IA decide">
          <ul className="list-disc space-y-1 py-3 pr-4 pl-8 text-sm text-slate-600">
            <li>Busca a resposta na base de conhecimento (perguntas frequentes e documentos) e responde citando a fonte ({config.data?.provedorIa === 'groq' ? 'modelos open source via Groq' : 'provedor simulado'}).</li>
            <li>Pergunta parecida com uma resposta já aprovada sai direto da memória, sem chamar a IA.</li>
            <li>Pediu para falar com uma pessoa: vai para a fila do setor certo e, se alguém da fila está disponível, já é distribuída.</li>
            <li>Não soube responder duas vezes seguidas: chama um humano em vez de inventar.</li>
            <li>Fora do horário ({config.data?.horarioAtendimento}), avisa quando o time volta.</li>
            <li>Nome e interesse citados na conversa viram dados do contato.</li>
          </ul>
        </Cartao>
      </div>
    </div>
  )
}
