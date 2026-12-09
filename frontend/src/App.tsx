import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from './lib/api'
import { useStatusTempoReal } from './lib/tempoReal'
import { useTesteCliente } from './lib/testeCliente'
import { InicioPage } from './pages/InicioPage'
import { SimuladorPage } from './pages/SimuladorPage'
import { AtendimentoPage } from './pages/AtendimentoPage'
import { LeadsPage } from './pages/LeadsPage'
import { ConhecimentoPage } from './pages/ConhecimentoPage'
import { ConfiguracoesPage } from './pages/ConfiguracoesPage'
import { GavetaCliente } from './components/layout/GavetaCliente'
import {
  IconeCelular,
  IconeConfig,
  IconeContatos,
  IconeConversas,
  IconeInicio,
  IconeTreinar,
} from './components/Icones'

export function App() {
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const conversas = useQuery({ queryKey: ['conversas'], queryFn: api.conversas })
  const pendentes = useQuery({ queryKey: ['pendentes'], queryFn: api.pendentes })
  const teste = useTesteCliente()
  const local = useLocation()
  const naFila = conversas.data?.filter((c) => c.estado === 'FILA').length ?? 0

  const principais = [
    { para: '/inicio', rotulo: 'Início', Icone: IconeInicio },
    { para: '/atendimento', rotulo: 'Conversas', Icone: IconeConversas, contador: naFila, dica: 'esperando atendente' },
    { para: '/leads', rotulo: 'Contatos', Icone: IconeContatos },
    { para: '/conhecimento', rotulo: 'Base de conhecimento', Icone: IconeTreinar, contador: pendentes.data?.length, dica: 'perguntas sem resposta' },
    { para: '/configuracoes', rotulo: 'Configurações', Icone: IconeConfig },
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
            <div className="text-xs text-white/65">Atendimento no WhatsApp</div>
          </div>
        </div>

        {local.pathname !== '/simulador' && (
          <div className="px-3 pb-3">
            <button
              onClick={teste.aberto ? teste.fechar : teste.abrir}
              className="flex w-full items-center justify-center gap-2 rounded-lg bg-zap-claro px-3 py-2.5 text-sm font-semibold text-emerald-950 shadow transition hover:brightness-105"
            >
              <IconeCelular />
              {teste.aberto ? 'Fechar o celular' : 'Testar como cliente'}
            </button>
          </div>
        )}

        <nav className="flex gap-1 overflow-x-auto px-2 pb-2 md:flex-1 md:flex-col md:overflow-visible md:pb-0">
          {principais.map(({ para, rotulo, Icone, contador, dica }) => (
            <ItemMenu key={para} para={para} rotulo={rotulo} Icone={Icone} contador={contador} dica={dica} />
          ))}
          <div className="mt-auto hidden px-3 pt-4 pb-1 text-[11px] font-semibold tracking-wide text-white/45 uppercase md:block">
            Demonstração
          </div>
          <ItemMenu para="/simulador" rotulo="Simulador" Icone={IconeCelular} />
        </nav>

        <div className="hidden space-y-2 border-t border-white/10 px-4 py-3 text-xs md:block">
          <StatusAoVivo />
          {config.data && (
            <div className="text-white/70" title={config.data.modeloIa ? `Modelo: ${config.data.modeloIa}` : 'Regras locais, sem chave de API'}>
              IA: {config.data.provedorIa === 'groq' ? 'Groq (open source)' : 'simulada'}
            </div>
          )}
          <div className="rounded-md bg-amber-300 px-2 py-1 text-center font-semibold text-amber-950">
            Projeto de demonstração
          </div>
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
            <Route path="/conhecimento" element={<ConhecimentoPage />} />
            <Route path="/configuracoes" element={<ConfiguracoesPage />} />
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
