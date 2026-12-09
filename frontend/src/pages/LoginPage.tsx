import { useState, type FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import { useSessao } from '../lib/sessao'

export function LoginPage() {
  const { entrar } = useSessao()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState<string | null>(null)
  const [enviando, setEnviando] = useState(false)

  async function enviar(e: FormEvent) {
    e.preventDefault()
    setErro(null)
    setEnviando(true)
    try {
      await entrar(email, senha)
    } catch (falha) {
      setErro(falha instanceof Error ? falha.message : 'Não foi possível entrar.')
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="grid min-h-screen md:grid-cols-[1.1fr_1fr]">
      <div className="relative hidden flex-col justify-between overflow-hidden bg-zap-verde-escuro p-10 text-white md:flex">
        <div className="flex items-center gap-3">
          <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-white/15 text-2xl">
            {config.data?.emoji ?? '💬'}
          </span>
          <div>
            <div className="text-lg font-semibold">{config.data?.nomeLoja}</div>
            <div className="text-sm text-white/70">Central de atendimento</div>
          </div>
        </div>
        <div className="max-w-md space-y-4">
          <h1 className="text-3xl leading-tight font-semibold">Todas as conversas do WhatsApp num lugar só.</h1>
          <ul className="space-y-2 text-white/80">
            <li>• A assistente virtual responde as dúvidas na hora, 24 horas por dia.</li>
            <li>• Quando o paciente precisa de uma pessoa, a conversa vai para o setor certo.</li>
            <li>• Filas, transferências, etiquetas e notas internas para a equipe.</li>
          </ul>
        </div>
        <div className="text-xs text-white/50">{config.data?.horarioAtendimento && `Atendimento humano: ${config.data.horarioAtendimento}`}</div>
        <div className="pointer-events-none absolute -right-24 -bottom-24 h-80 w-80 rounded-full bg-white/5" />
      </div>

      <div className="flex items-center justify-center p-6">
        <form onSubmit={enviar} className="w-full max-w-sm space-y-5">
          <div>
            <h2 className="text-2xl font-semibold text-slate-900">Entrar</h2>
            <p className="mt-1 text-sm text-slate-500">Use o e-mail e a senha que a gestão cadastrou para você.</p>
          </div>
          <label className="block">
            <span className="text-sm font-medium text-slate-700">E-mail</span>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="username"
              required
              autoFocus
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 outline-none focus:border-zap-verde focus:ring-2 focus:ring-zap-verde/20"
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium text-slate-700">Senha</span>
            <input
              type="password"
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              autoComplete="current-password"
              required
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 outline-none focus:border-zap-verde focus:ring-2 focus:ring-zap-verde/20"
            />
          </label>
          {erro && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{erro}</p>}
          <button
            disabled={enviando}
            className="w-full rounded-lg bg-zap-verde py-2.5 font-semibold text-white transition hover:bg-zap-verde-escuro disabled:opacity-60"
          >
            {enviando ? 'Entrando…' : 'Entrar'}
          </button>
        </form>
      </div>
    </div>
  )
}
