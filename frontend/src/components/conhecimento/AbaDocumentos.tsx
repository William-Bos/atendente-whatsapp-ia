import { useRef, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../lib/api'
import { dataHora } from '../../lib/formatar'
import { Cartao } from '../Etiquetas'

export function AbaDocumentos() {
  const queryClient = useQueryClient()
  const documentos = useQuery({ queryKey: ['documentos'], queryFn: api.documentos })
  const [aberto, setAberto] = useState<number | null>(null)
  const [titulo, setTitulo] = useState('')
  const [conteudo, setConteudo] = useState('')
  const arquivoRef = useRef<HTMLInputElement>(null)
  const atualizar = () => {
    queryClient.invalidateQueries({ queryKey: ['documentos'] })
    queryClient.invalidateQueries({ queryKey: ['documento'] })
    queryClient.invalidateQueries({ queryKey: ['memoria'] })
  }

  const criar = useMutation({
    mutationFn: api.criarDocumento,
    onSuccess: (d) => {
      setTitulo('')
      setConteudo('')
      setAberto(d.id)
      atualizar()
    },
  })
  const enviar = useMutation({
    mutationFn: (arquivo: File) => api.enviarArquivo(arquivo),
    onSuccess: (d) => {
      setAberto(d.id)
      atualizar()
    },
  })
  const alternar = useMutation({
    mutationFn: ({ id, ativo }: { id: number; ativo: boolean }) => api.atualizarDocumento(id, { ativo }),
    onSuccess: atualizar,
  })
  const remover = useMutation({ mutationFn: api.removerDocumento, onSuccess: atualizar })

  function salvar(e: FormEvent) {
    e.preventDefault()
    criar.mutate({ titulo, conteudo })
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[1fr_420px]">
      <div className="space-y-3">
        <p className="text-sm text-slate-500">
          Catálogo, políticas, manual, roteiro de vendas: tudo que a IA pode consultar. Cada documento é dividido em
          trechos por assunto e só os trechos ligados à pergunta vão para a IA.
        </p>
        {documentos.data?.map((d) => (
          <div key={d.id} className={`rounded-xl border bg-white shadow-sm ${d.ativo ? 'border-slate-200' : 'border-dashed border-slate-300 opacity-60'}`}>
            <div className="flex items-start gap-3 p-4">
              <span className="text-2xl">📄</span>
              <div className="min-w-0 flex-1">
                <button onClick={() => setAberto(aberto === d.id ? null : d.id)} className="text-left font-medium hover:underline">
                  {d.titulo}
                </button>
                <div className="text-xs text-slate-500">
                  {d.totalTrechos} trechos · {d.caracteres.toLocaleString('pt-BR')} caracteres
                  {d.nomeArquivo && ` · ${d.nomeArquivo}`} · {dataHora(d.criadoEm)}
                  {!d.ativo && ' · desativado'}
                </div>
              </div>
              <div className="flex shrink-0 gap-2 text-sm">
                <button onClick={() => alternar.mutate({ id: d.id, ativo: !d.ativo })} className="text-zap-verde underline">
                  {d.ativo ? 'Desativar' : 'Ativar'}
                </button>
                <button
                  onClick={() => window.confirm(`Remover "${d.titulo}"?`) && remover.mutate(d.id)}
                  className="text-slate-500 underline hover:text-red-600"
                >
                  Remover
                </button>
              </div>
            </div>
            {aberto === d.id && <Trechos id={d.id} />}
          </div>
        ))}
      </div>

      <div className="space-y-4 lg:sticky lg:top-6 lg:self-start">
        <Cartao titulo="Enviar arquivo">
          <div className="space-y-2 p-4 text-sm">
            <p className="text-slate-500">.txt, .md ou .pdf com texto (até 5 MB).</p>
            <input
              ref={arquivoRef}
              type="file"
              accept=".txt,.md,.pdf"
              aria-label="Arquivo do documento"
              onChange={(e) => e.target.files?.[0] && enviar.mutate(e.target.files[0])}
              className="block w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-zap-verde file:px-3 file:py-1.5 file:font-semibold file:text-white"
            />
            {enviar.isPending && <p className="text-slate-500">Lendo e dividindo em trechos…</p>}
            {enviar.isError && <p className="text-xs text-red-600">{enviar.error.message}</p>}
          </div>
        </Cartao>
        <Cartao titulo="Ou colar o texto">
          <form onSubmit={salvar} className="space-y-3 p-4 text-sm">
            <input
              value={titulo}
              onChange={(e) => setTitulo(e.target.value)}
              placeholder="Título (ex.: Política de trocas)"
              className="w-full rounded-md border border-slate-200 px-2 py-1.5"
              required
              minLength={3}
            />
            <textarea
              value={conteudo}
              onChange={(e) => setConteudo(e.target.value)}
              rows={8}
              placeholder={'Separe os assuntos com uma linha em branco.\n\nTrocas\nMóveis sob medida não têm troca...'}
              className="w-full rounded-md border border-slate-200 px-2 py-1.5"
              required
              minLength={20}
            />
            {criar.isError && <p className="text-xs text-red-600">{criar.error.message}</p>}
            <button disabled={criar.isPending} className="rounded-lg bg-zap-verde px-4 py-2 font-semibold text-white disabled:opacity-50">
              Adicionar à base
            </button>
          </form>
        </Cartao>
      </div>
    </div>
  )
}

function Trechos({ id }: { id: number }) {
  const documento = useQuery({ queryKey: ['documento', id], queryFn: () => api.documento(id) })
  return (
    <ol className="space-y-2 border-t border-slate-100 bg-slate-50 p-4">
      {documento.data?.trechos.map((t) => (
        <li key={t.id} className="rounded-lg bg-white p-2.5 text-xs whitespace-pre-line text-slate-600 shadow-sm">
          <span className="mr-1 font-semibold text-slate-400">Trecho {t.ordem + 1}</span>
          {t.texto}
        </li>
      ))}
    </ol>
  )
}
