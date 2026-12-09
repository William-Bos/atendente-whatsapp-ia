import { useState } from 'react'
import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type StatusAtendente } from './lib/api'
import { useSessao } from './lib/sessao'
import { PONTO_STATUS, ROTULO_STATUS_ATENDENTE } from './lib/formatar'
import { Avatar } from './components/Etiquetas'
import { LoginPage } from './pages/LoginPage'
import { EquipePage } from './pages/EquipePage'
import { useStatusTempoReal } from './lib/tempoReal'
import { useTesteCliente } from './lib/testeCliente'
import { InicioPage } from './pages/InicioPage'
import { SimuladorPage } from './pages/SimuladorPage'
import { AtendimentoPage } from './pages/AtendimentoPage'
import { LeadsPage } from './pages/LeadsPage'
import { ConhecimentoPage } from './pages/ConhecimentoPage'
import { ConfiguracoesPage } from './pages/ConfiguracoesPage'
import { AgendaPage } from './pages/AgendaPage'
import { GavetaCliente } from './components/layout/GavetaCliente'
import {
  IconeAgenda,
  IconeCelular,
  IconeConfig,
  IconeContatos,
  IconeConversas,
  IconeEquipe,
  IconeInicio,
  IconeTreinar,
} from './components/Icones'

export function App() {
  const { token, usuario } = useSessao()
  if (!token) return <LoginPage />
  if (!usuario) return <div className="flex min-h-screen items-center justify-center text-sm text-slate-500">Carregando…</div>
  return <Painel />
}

function Painel() {
  const { gestor } = useSessao()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const contagem = useQuery({ queryKey: ['contagem'], queryFn: api.contagem })
  const pendentes = useQuery({ queryKey: ['pendentes'], queryFn: api.pendentes })
  const teste = useTesteCliente()
  const local = useLocation()
  const paraMim = (contagem.data?.minhas ?? 0) + (contagem.data?.fila ?? 0)

  const principais = [
    { para: '/inicio', rotulo: 'Início', Icone: IconeInicio },
    { para: '/atendimento', rotulo: 'Conversas', Icone: IconeConversas, contador: paraMim, dica: 'suas conversas e fila' },
    ...(config.data?.agendamentoOnline ? [{ para: '/agenda', rotulo: 'Agenda', Icone: IconeAgenda }] : []),
    { para: '/leads', rotulo: 'Contatos', Icone: IconeContatos },
    { para: '/conhecimento', rotulo: 'Base de conhecimento', Icone: IconeTreinar, contador: pendentes.data?.length, dica: 'perguntas sem resposta' },
    { para: '/equipe', rotulo: 'Equipe e filas', Icone: IconeEquipe },
    ...(gestor ? [{ para: '/configuracoes', rotulo: 'Configurações', Icone: IconeConfig }] : []),
  ]

  return (
    <div className={`min-h-screen md:flex ${teste.aberto ? 'md:pr-[400px]' : ''}`}>
      <aside className="flex shrink-0 flex-col bg-zap-verde-escuro text-white md:sticky md:top-0 md:h-screen md:w-60">
        <div className="flex items-center gap-2.5 px-4 py-4">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white/15 text-lg" aria-hidden>
            {config.data?.emoji ?? '💬'}
          </span>
          <div className="min-w-0 leading-tight">
            <div className="line-clamp-2 font-semibold">{config.data?.nomeLoja ?? 'Carregando…'}</div>
            <div className="text-xs text-white/65">Central de atendimento</div>
          </div>
        </div>

        {local.pathname !== '/simulador' && (
          <div className="px-3 pb-3">
            <button
              onClick={teste.aberto ? teste.fechar : teste.abrir}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-zap-claro px-3 py-2.5 text-sm font-semibold text-emerald-950 shadow transition hover:brightness-105"
            >
              <IconeCelular />
              {teste.aberto ? 'Fechar o celular' : 'Testar no celular'}
            </button>
          </div>
        )}

        <nav className="flex gap-1 overflow-x-auto px-2 pb-2 md:flex-1 md:flex-col md:overflow-visible md:pb-0">
          {principais.map(({ para, rotulo, Icone, contador, dica }) => (
            <ItemMenu key={para} para={para} rotulo={rotulo} Icone={Icone} contador={contador} dica={dica} />
          ))}
          <div className="mt-auto hidden px-3 pt-4 pb-1 text-[11px] font-semibold tracking-wide text-white/45 uppercase md:block">
            Ferramentas
          </div>
          <ItemMenu para="/simulador" rotulo="Simulador de WhatsApp" Icone={IconeCelular} />
        </nav>

        <div className="hidden space-y-2 border-t border-white/10 px-3 py-3 text-xs md:block">
          <div className="flex items-center justify-between gap-2 px-1 text-white/70">
            <StatusAoVivo />
            {config.data && (
              <span title={config.data.modeloIa ? `Modelo: ${config.data.modeloIa}` : 'Regras locais, sem chave de API'}>
                IA {config.data.provedorIa === 'groq' ? 'Groq' : 'local'}
              </span>
            )}
          </div>
          <CartaoUsuario />
        </div>
      </aside>

      <main className="min-w-0 flex-1 px-4 py-6 md:px-8">
        <div className="mx-auto max-w-[1300px]">
          <Routes>
            <Route path="/" element={<Navigate to="/inicio" replace />} />
            <Route path="/inicio" element={<InicioPage />} />
            <Route path="/simulador" element={<SimuladorPage />} />
            <Route path="/atendimento" element={<AtendimentoPage />} />
            <Route path="/atendimento/:id" element={<AtendimentoPage />} />
            <Route path="/leads" element={<LeadsPage />} />
            <Route path="/agenda" element={<AgendaPage />} />
            <Route path="/conhecimento" element={<ConhecimentoPage />} />
            <Route path="/equipe" element={<EquipePage />} />
            <Route path="/configuracoes" element={gestor ? <ConfiguracoesPage /> : <Navigate to="/inicio" replace />} />
            <Route path="*" element={<Navigate to="/inicio" replace />} />
          </Routes>
        </div>
      </main>

      <GavetaCliente />
    </div>
  )
}

function ItemMenu({
  para,
  rotulo,
  Icone,
  contador,
  dica,
}: {
  para: string
  rotulo: string
  Icone: (p: { className?: string }) => React.ReactNode
  contador?: number
  dica?: string
}) {
  return (
    <NavLink
      to={para}
      className={({ isActive }) =>
        `flex shrink-0 items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition ${
          isActive ? 'bg-white/15 text-white' : 'text-white/75 hover:bg-white/10 hover:text-white'
        }`
      }
    >
      <Icone className="h-5 w-5 shrink-0" />
      <span className="flex-1">{rotulo}</span>
      {!!contador && (
        <span className="rounded-full bg-amber-300 px-1.5 text-xs font-bold text-amber-950" title={`${contador} ${dica ?? ''}`}>
          {contador}
        </span>
      )}
    </NavLink>
  )
}

function StatusAoVivo() {
  const status = useStatusTempoReal()
  const [cor, texto] = {
    'ao-vivo': ['bg-emerald-400', 'Atualizando ao vivo'],
    conectando: ['bg-amber-300', 'Conectando…'],
    offline: ['bg-red-400', 'Reconectando…'],
    consulta: ['bg-emerald-400', 'Atualiza a cada 2s'],
  }[status]
  return (
    <div className="flex items-center gap-1.5 text-white/70">
      <span className={`h-2 w-2 rounded-full ${cor}`} />
      {texto}
    </div>
  )
}

function CartaoUsuario() {
  const { usuario, sair } = useSessao()
  const queryClient = useQueryClient()
  const [aberto, setAberto] = useState(false)
  const mudar = useMutation({
    mutationFn: (status: StatusAtendente) => api.meuStatus(status),
    onSuccess: (eu) => {
      queryClient.setQueryData(['eu'], eu)
      queryClient.invalidateQueries({ queryKey: ['equipe'] })
      queryClient.invalidateQueries({ queryKey: ['contagem'] })
      setAberto(false)
    },
  })
  if (!usuario) return null
  return (
    <div className="relative">
      <button
        onClick={() => setAberto(!aberto)}
        className="flex w-full items-center gap-2.5 rounded-lg px-2 py-2 text-left transition hover:bg-white/10"
        aria-label="Seu status"
      >
        <Avatar id={usuario.id} nome={usuario.nome} status={usuario.status} />
        <span className="min-w-0 flex-1 leading-tight">
          <span className="block truncate text-sm font-medium text-white">{usuario.nome}</span>
          <span className="block text-white/60">
            {ROTULO_STATUS_ATENDENTE[usuario.status]} · {usuario.carga}/{usuario.limiteConversas} conversas
          </span>
        </span>
      </button>
      {aberto && (
        <div className="absolute bottom-full left-0 z-20 mb-1 w-full overflow-hidden rounded-lg bg-white text-sm text-slate-700 shadow-lg ring-1 ring-black/5">
          {(['ONLINE', 'PAUSA', 'OFFLINE'] as StatusAtendente[]).map((s) => (
            <button
              key={s}
              onClick={() => mudar.mutate(s)}
              className={`flex w-full items-center gap-2 px-3 py-2 hover:bg-slate-50 ${usuario.status === s ? 'font-semibold' : ''}`}
            >
              <span className={`h-2.5 w-2.5 rounded-full ${PONTO_STATUS[s]}`} />
              {ROTULO_STATUS_ATENDENTE[s]}
              <span className="ml-auto text-[11px] font-normal text-slate-400">
                {s === 'ONLINE' ? 'recebe conversas' : 'não recebe'}
              </span>
            </button>
          ))}
          <button onClick={sair} className="w-full border-t border-slate-100 px-3 py-2 text-left text-red-600 hover:bg-red-50">
            Sair
          </button>
        </div>
      )}
    </div>
  )
}
