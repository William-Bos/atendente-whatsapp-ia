import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type InteresseNegocio, type Negocio, type NegocioSalvo } from '../lib/api'
import { useSearchParams } from 'react-router-dom'
import { Cartao } from '../components/Etiquetas'
import { AbaEtiquetas, AbaRespostasRapidas } from '../components/configuracoes/AbasEquipe'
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
    agendamentoOnline: n.agendamentoOnline,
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

const ABAS = [
  { id: 'perfil', rotulo: 'Perfil e horário' },
  { id: 'etiquetas', rotulo: 'Etiquetas' },
  { id: 'respostas', rotulo: 'Respostas rápidas' },
] as const

export function ConfiguracoesPage() {
  const negocio = useQuery({ queryKey: ['negocio'], queryFn: api.negocio })
  const [form, setForm] = useState<Formulario | null>(null)
  const [parametros, setParametros] = useSearchParams()
  const aba = parametros.get('aba') ?? 'perfil'

  useEffect(() => {
    if (negocio.data) setForm(paraFormulario(negocio.data))
  }, [negocio.data])

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Configurações</h1>
        <p className="text-sm text-slate-500">Como a clínica se apresenta, horário de atendimento, etiquetas e textos prontos da equipe.</p>
      </div>
      <div className="flex gap-1 border-b border-slate-200">
        {ABAS.map((a) => (
          <button
            key={a.id}
            onClick={() => setParametros(a.id === 'perfil' ? {} : { aba: a.id }, { replace: true })}
            className={`-mb-px border-b-2 px-3 py-2 text-sm ${aba === a.id ? 'border-zap-verde font-semibold' : 'border-transparent text-slate-500 hover:text-slate-700'}`}
          >
            {a.rotulo}
          </button>
        ))}
      </div>

      {aba === 'perfil' && form && negocio.data && <FormularioNegocio form={form} setForm={setForm} salvo={negocio.data} />}
      {aba === 'etiquetas' && <AbaEtiquetas />}
      {aba === 'respostas' && <AbaRespostasRapidas />}
    </div>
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
            <Campo rotulo="Como o atendente se apresenta" dica={`“Aqui é Fernanda, ${form.cargoAtendente} da ${form.nome}”`}>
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

          <Cartao titulo="Agenda pelo WhatsApp">
            <div className="space-y-3 p-4 text-sm">
              <label className="flex items-start gap-2">
                <input
                  type="checkbox"
                  className="mt-0.5"
                  checked={form.agendamentoOnline}
                  onChange={(e) => muda('agendamentoOnline', e.target.checked)}
                />
                <span>
                  <strong>A IA marca a avaliação sozinha.</strong> Quando o paciente pede horário, ela mostra os horários livres
                  e confirma a consulta, sem passar pela equipe.
                </span>
              </label>
              <p className="text-xs text-slate-500">
                Horários de 1 hora dentro do horário de atendimento, com pelo menos 2 horas de antecedência e até 14 dias
                à frente. Um horário ocupado nunca é oferecido de novo. A equipe vê tudo em Agenda.
              </p>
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
