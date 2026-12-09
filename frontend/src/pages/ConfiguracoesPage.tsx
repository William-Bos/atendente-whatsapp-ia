import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type InteresseNegocio, type Negocio, type NegocioSalvo } from '../lib/api'
import { Cartao } from '../components/Etiquetas'
import { TextoWhatsApp } from '../components/TextoWhatsApp'

const DIAS = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']

/** Interesse com as palavras num campo só, do jeito que a pessoa digita. */
type InteresseForm = { codigo?: string | null; rotulo: string; palavras: string }

type Formulario = Omit<Negocio, 'interesses'> & { interesses: InteresseForm[] }

function paraFormulario(n: NegocioSalvo): Formulario {
  return {
    nome: n.nome,
    segmento: n.segmento,
    tomDeVoz: n.tomDeVoz,
    cargoAtendente: n.cargoAtendente,
    emoji: n.emoji,
    apresentacao: n.apresentacao,
    perguntaMenu: n.perguntaMenu,
    respostaInteresse: n.respostaInteresse,
    expediente: n.expediente,
    atendentes: n.atendentes,
    interesses: n.interesses.map((i) => ({ codigo: i.codigo, rotulo: i.rotulo, palavras: i.palavras.join(', ') })),
  }
}

function paraApi(f: Formulario): Negocio {
  const interesses: InteresseNegocio[] = f.interesses.map((i) => ({
    codigo: i.codigo,
    rotulo: i.rotulo,
    palavras: i.palavras.split(',').map((p) => p.trim()).filter(Boolean),
  }))
  return { ...f, interesses }
}

export function ConfiguracoesPage() {
  const negocio = useQuery({ queryKey: ['negocio'], queryFn: api.negocio })
  const [form, setForm] = useState<Formulario | null>(null)

  useEffect(() => {
    if (negocio.data) setForm(paraFormulario(negocio.data))
  }, [negocio.data])

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Configurações do negócio</h1>
        <p className="text-sm text-slate-500">
          O mesmo atendente serve para qualquer negócio: escolha um modelo pronto ou ajuste nome, horário, atendentes,
          o que o cliente procura e o tom de voz da IA.
        </p>
      </div>

      <ModelosProntos />

      {form && negocio.data && <FormularioNegocio form={form} setForm={setForm} salvo={negocio.data} />}
    </div>
  )
}

function ModelosProntos() {
  const queryClient = useQueryClient()
  const modelos = useQuery({ queryKey: ['modelos-negocio'], queryFn: api.modelosNegocio })
  const [confirmando, setConfirmando] = useState<string | null>(null)
  const [exemplos, setExemplos] = useState(true)
  const aplicar = useMutation({
    mutationFn: (codigo: string) => api.aplicarModelo(codigo, exemplos),
    onSuccess: () => {
      setConfirmando(null)
      queryClient.invalidateQueries()
    },
  })

  return (
    <Cartao titulo="Modelos prontos">
      <div className="grid gap-3 p-4 md:grid-cols-3">
        {modelos.data?.map((m) => (
          <div
            key={m.codigo}
            className={`flex flex-col rounded-xl border p-4 ${m.atual ? 'border-zap-verde ring-1 ring-zap-verde' : 'border-slate-200'}`}
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <span className="text-2xl" aria-hidden>{m.emoji}</span>
                <div>
                  <div className="font-semibold">{m.titulo}</div>
                  <div className="text-xs text-slate-500">{m.nome}</div>
                </div>
              </div>
              {m.atual && <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-800">Em uso</span>}
            </div>
            <p className="mt-2 flex-1 text-sm text-slate-600">{m.descricao}</p>

            {confirmando === m.codigo ? (
              <div className="mt-3 space-y-2 rounded-lg bg-amber-50 p-3 text-sm">
                <p className="text-amber-900">
                  Isso troca perguntas frequentes, documentos e configurações, e apaga conversas, leads, memória e
                  pendências atuais.
                </p>
                <label className="flex items-center gap-2 text-slate-700">
                  <input type="checkbox" checked={exemplos} onChange={(e) => setExemplos(e.target.checked)} />
                  Gerar uma semana de conversas de exemplo
                </label>
                <div className="flex gap-2">
                  <button
                    onClick={() => aplicar.mutate(m.codigo)}
                    disabled={aplicar.isPending}
                    className="rounded-md bg-zap-verde px-3 py-1.5 font-medium text-white hover:bg-zap-verde-escuro disabled:opacity-60"
                  >
                    {aplicar.isPending ? 'Aplicando…' : 'Confirmar'}
                  </button>
                  <button onClick={() => setConfirmando(null)} className="rounded-md px-3 py-1.5 text-slate-600 hover:bg-white">
                    Cancelar
                  </button>
                </div>
                {aplicar.isError && <p className="text-red-700">{aplicar.error.message}</p>}
              </div>
            ) : (
              <button
                onClick={() => setConfirmando(m.codigo)}
                className="mt-3 self-start rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium hover:border-zap-verde hover:text-zap-verde"
              >
                {m.atual ? 'Recomeçar com este modelo' : 'Usar este modelo'}
              </button>
            )}
          </div>
        ))}
      </div>
    </Cartao>
  )
}

function FormularioNegocio({
  form,
  setForm,
  salvo,
}: {
  form: Formulario
  setForm: (f: Formulario) => void
  salvo: NegocioSalvo
}) {
  const queryClient = useQueryClient()
  const [novoAtendente, setNovoAtendente] = useState('')
  const salvar = useMutation({
    mutationFn: () => api.salvarNegocio(paraApi(form)),
    onSuccess: () => queryClient.invalidateQueries(),
  })
  const muda = <K extends keyof Formulario>(campo: K, valor: Formulario[K]) => {
    salvar.reset()
    setForm({ ...form, [campo]: valor })
  }

  const enviar = (e: FormEvent) => {
    e.preventDefault()
    salvar.mutate()
  }

  const mudaInteresse = (i: number, campo: keyof InteresseForm, valor: string) =>
    muda('interesses', form.interesses.map((item, j) => (j === i ? { ...item, [campo]: valor } : item)))

  const mudaDia = (dia: number, faixa: [string, string] | null) => {
    const expediente = { ...form.expediente }
    if (faixa) expediente[String(dia)] = faixa
    else delete expediente[String(dia)]
    muda('expediente', expediente)
  }

  const exemploInteresse = form.interesses[0]?.rotulo ?? 'opção escolhida'

  return (
    <form onSubmit={enviar} className="grid gap-5 xl:grid-cols-[1fr_360px]">
      <div className="space-y-5">
        <Cartao titulo="Identidade">
          <div className="grid gap-4 p-4 md:grid-cols-2">
            <Campo rotulo="Nome do negócio">
              <input value={form.nome} onChange={(e) => muda('nome', e.target.value)} className={ENTRADA} maxLength={80} />
            </Campo>
            <Campo rotulo="Segmento" dica="Ajuda a IA a entender o contexto.">
              <input value={form.segmento} onChange={(e) => muda('segmento', e.target.value)} className={ENTRADA} maxLength={80} />
            </Campo>
            <Campo rotulo="Como o atendente se apresenta" dica={`“Aqui é ${form.atendentes[0] ?? 'Ana'}, ${form.cargoAtendente} da ${form.nome}”`}>
              <input value={form.cargoAtendente} onChange={(e) => muda('cargoAtendente', e.target.value)} className={ENTRADA} maxLength={40} />
            </Campo>
            <Campo rotulo="Emoji da saudação">
              <input value={form.emoji} onChange={(e) => muda('emoji', e.target.value)} className={`${ENTRADA} w-24`} maxLength={8} />
            </Campo>
            <Campo rotulo="Tom de voz da IA" dica="Vai nas instruções do modelo da Groq." largo>
              <textarea value={form.tomDeVoz} onChange={(e) => muda('tomDeVoz', e.target.value)} className={`${ENTRADA} h-20`} maxLength={400} />
            </Campo>
          </div>
        </Cartao>

        <Cartao titulo="O que o cliente procura">
          <div className="space-y-2 p-4">
            <p className="text-sm text-slate-500">
              Viram as opções do menu no WhatsApp (até 9) e o “interesse” do lead. As palavras fazem a IA reconhecer o
              interesse quando o cliente escreve em vez de tocar no menu.
            </p>
            {form.interesses.map((item, i) => (
              <div key={i} className="grid gap-2 md:grid-cols-[200px_1fr_auto]">
                <input
                  value={item.rotulo}
                  onChange={(e) => mudaInteresse(i, 'rotulo', e.target.value)}
                  placeholder="Opção do menu"
                  aria-label="Opção do menu"
                  maxLength={24}
                  className={ENTRADA}
                />
                <input
                  value={item.palavras}
                  onChange={(e) => mudaInteresse(i, 'palavras', e.target.value)}
                  placeholder="palavras, separadas, por vírgula"
                  aria-label={`Palavras que indicam ${item.rotulo}`}
                  className={ENTRADA}
                />
                <button
                  type="button"
                  onClick={() => muda('interesses', form.interesses.filter((_, j) => j !== i))}
                  className="rounded-md px-2 text-sm text-slate-400 hover:bg-red-50 hover:text-red-600"
                  aria-label={`Remover ${item.rotulo}`}
                >
                  Remover
                </button>
              </div>
            ))}
            {form.interesses.length < 9 && (
              <button
                type="button"
                onClick={() => muda('interesses', [...form.interesses, { rotulo: '', palavras: '' }])}
                className="text-sm font-medium text-zap-verde hover:underline"
              >
                + Adicionar opção
              </button>
            )}
          </div>
        </Cartao>

        <div className="grid gap-5 lg:grid-cols-2">
          <Cartao titulo="Horário de atendimento humano">
            <div className="space-y-1.5 p-4">
              <p className="pb-1 text-sm text-slate-500">A IA responde 24h. Fora deste horário, ela avisa quando o time volta.</p>
              {DIAS.map((nome, dia) => {
                const faixa = form.expediente[String(dia)]
                return (
                  <div key={dia} className="flex items-center gap-2 text-sm">
                    <label className="flex w-28 items-center gap-2">
                      <input
                        type="checkbox"
                        checked={!!faixa}
                        onChange={(e) => mudaDia(dia, e.target.checked ? ['09:00', '18:00'] : null)}
                      />
                      {nome}
                    </label>
                    {faixa ? (
                      <>
                        <input type="time" value={faixa[0]} onChange={(e) => mudaDia(dia, [e.target.value, faixa[1]])} className={`${ENTRADA} w-28`} aria-label={`${nome}: abre`} />
                        <span className="text-slate-400">às</span>
                        <input type="time" value={faixa[1]} onChange={(e) => mudaDia(dia, [faixa[0], e.target.value])} className={`${ENTRADA} w-28`} aria-label={`${nome}: fecha`} />
                      </>
                    ) : (
                      <span className="text-slate-400">Fechado</span>
                    )}
                  </div>
                )
              })}
            </div>
          </Cartao>

          <Cartao titulo="Atendentes">
            <div className="space-y-3 p-4">
              <div className="flex flex-wrap gap-2">
                {form.atendentes.map((a) => (
                  <span key={a} className="flex items-center gap-1 rounded-full bg-slate-100 py-1 pr-1 pl-3 text-sm">
                    {a}
                    <button
                      type="button"
                      onClick={() => muda('atendentes', form.atendentes.filter((x) => x !== a))}
                      className="rounded-full px-1.5 text-slate-400 hover:bg-red-100 hover:text-red-600"
                      aria-label={`Remover ${a}`}
                    >
                      ×
                    </button>
                  </span>
                ))}
              </div>
              <div className="flex gap-2">
                <input
                  value={novoAtendente}
                  onChange={(e) => setNovoAtendente(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault()
                      if (novoAtendente.trim()) muda('atendentes', [...form.atendentes, novoAtendente.trim()])
                      setNovoAtendente('')
                    }
                  }}
                  placeholder="Nome do atendente"
                  aria-label="Nome do novo atendente"
                  className={ENTRADA}
                  maxLength={40}
                />
                <button
                  type="button"
                  onClick={() => {
                    if (novoAtendente.trim()) muda('atendentes', [...form.atendentes, novoAtendente.trim()])
                    setNovoAtendente('')
                  }}
                  className="rounded-md border border-slate-300 px-3 text-sm hover:border-zap-verde"
                >
                  Adicionar
                </button>
              </div>
            </div>
          </Cartao>
        </div>

        <Cartao titulo="Mensagens do bot">
          <div className="grid gap-4 p-4">
            <Campo rotulo="Apresentação (na saudação)">
              <input value={form.apresentacao} onChange={(e) => muda('apresentacao', e.target.value)} className={ENTRADA} maxLength={200} />
            </Campo>
            <Campo rotulo="Pergunta do menu">
              <input value={form.perguntaMenu} onChange={(e) => muda('perguntaMenu', e.target.value)} className={ENTRADA} maxLength={100} />
            </Campo>
            <Campo rotulo="Resposta quando o cliente escolhe uma opção" dica="Use {interesse} onde entra a opção escolhida.">
              <textarea value={form.respostaInteresse} onChange={(e) => muda('respostaInteresse', e.target.value)} className={`${ENTRADA} h-20`} maxLength={400} />
            </Campo>
          </div>
        </Cartao>
      </div>

      <div className="space-y-4 xl:sticky xl:top-4 xl:self-start">
        <Cartao titulo="Prévia no WhatsApp">
          <div className="space-y-2 bg-[#efeae2] p-4 text-sm">
            <Balao>
              <TextoWhatsApp texto={`Olá, Maria! Sou a assistente virtual da *${form.nome}* ${form.emoji}\n${form.apresentacao} ${form.perguntaMenu}`} />
              <div className="mt-2 border-t border-slate-100 pt-1.5 text-center text-xs font-medium text-sky-600">☰ Ver opções</div>
            </Balao>
            <div className="ml-6 rounded-lg bg-white/70 p-2 text-xs text-slate-600">
              {form.interesses.filter((i) => i.rotulo).map((i) => (
                <div key={i.rotulo} className="border-b border-slate-100 py-1 last:border-0">{i.rotulo}</div>
              ))}
              <div className="py-1">Falar com atendente</div>
            </div>
            <Balao>
              <TextoWhatsApp texto={form.respostaInteresse.replace('{interesse}', exemploInteresse)} />
            </Balao>
          </div>
        </Cartao>

        <div className="rounded-xl border border-slate-200 bg-white p-4 text-sm shadow-sm">
          <div className="text-slate-500">
            Modelo de origem: <strong className="text-slate-700">{salvo.modelo}</strong>
            {salvo.editado && ' (personalizado)'}
          </div>
          <div className="mt-1 text-slate-500">Horário salvo: {salvo.descricaoHorario}</div>
          <button
            type="submit"
            disabled={salvar.isPending}
            className="mt-3 w-full rounded-md bg-zap-verde px-3 py-2 font-medium text-white hover:bg-zap-verde-escuro disabled:opacity-60"
          >
            {salvar.isPending ? 'Salvando…' : 'Salvar configurações'}
          </button>
          {salvar.isError && <p className="mt-2 text-red-700" role="alert">{salvar.error.message}</p>}
          {salvar.isSuccess && <p className="mt-2 text-emerald-700" role="status">Salvo! O bot já usa as novas configurações.</p>}
          <p className="mt-2 text-xs text-slate-400">
            Salvar não mexe na base de conhecimento. Para trocar perguntas frequentes e documentos de uma vez, use um modelo pronto.
          </p>
        </div>
      </div>
    </form>
  )
}

const ENTRADA =
  'w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm focus:border-zap-verde focus:ring-1 focus:ring-zap-verde focus:outline-none'

function Campo({ rotulo, dica, largo, children }: { rotulo: string; dica?: string; largo?: boolean; children: ReactNode }) {
  return (
    <label className={`block space-y-1 ${largo ? 'md:col-span-2' : ''}`}>
      <span className="text-sm font-medium text-slate-700">{rotulo}</span>
      {children}
      {dica && <span className="block text-xs text-slate-400">{dica}</span>}
    </label>
  )
}

function Balao({ children }: { children: ReactNode }) {
  return <div className="max-w-[85%] rounded-lg rounded-tl-none bg-white px-3 py-2 shadow-sm">{children}</div>
}
