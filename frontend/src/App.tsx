import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from './lib/api'
import { useStatusTempoReal } from './lib/tempoReal'
import { SimuladorPage } from './pages/SimuladorPage'
import { AtendimentoPage } from './pages/AtendimentoPage'
import { LeadsPage } from './pages/LeadsPage'
import { ConhecimentoPage } from './pages/ConhecimentoPage'
import { ConfiguracoesPage } from './pages/ConfiguracoesPage'

export function App() {
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const conversas = useQuery({ queryKey: ['conversas'], queryFn: api.conversas })
  const naFila = conversas.data?.filter((c) => c.estado === 'FILA').length ?? 0

  const links = [
    { para: '/simulador', rotulo: 'Simulador' },
    { para: '/atendimento', rotulo: 'Atendimento', contador: naFila },
    { para: '/leads', rotulo: 'Leads e métricas' },
    { para: '/conhecimento', rotulo: 'Base de conhecimento' },
    { para: '/configuracoes', rotulo: 'Configurações' },
  ]

  return (
    <div className="min-h-screen">
      <header className="bg-zap-verde-escuro text-white">
        <div className="mx-auto flex max-w-[1400px] flex-wrap items-center gap-x-8 gap-y-2 px-6 py-3">
          <div className="flex items-center gap-2.5">
            <img src="/favicon.svg" alt="" className="h-8 w-8" />
            <div className="leading-tight">
              <div className="font-semibold">{config.data?.nomeLoja ?? 'Carregando…'}</div>
              <div className="text-xs text-white/70">Atendente de WhatsApp com IA</div>
            </div>
          </div>
          <nav className="flex flex-wrap gap-1">
            {links.map((l) => (
              <NavLink
                key={l.para}
                to={l.para}
                className={({ isActive }) =>
                  `flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition ${
                    isActive ? 'bg-white/15' : 'text-white/80 hover:bg-white/10 hover:text-white'
                  }`
                }
              >
                {l.rotulo}
                {!!l.contador && (
                  <span className="rounded-full bg-amber-300 px-1.5 text-xs font-bold text-amber-950">{l.contador}</span>
                )}
              </NavLink>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-2 text-xs">
            <IndicadorAoVivo />
            {config.data && (
              <span
                className="rounded-full bg-white/10 px-3 py-1"
                title={config.data.modeloIa ? `Modelo: ${config.data.modeloIa}` : 'Regras locais, sem chave de API'}
              >
                IA: {config.data.provedorIa === 'groq' ? `Groq · ${config.data.modeloIa}` : 'simulada'}
              </span>
            )}
            <span className="rounded-full bg-amber-300 px-3 py-1 font-semibold text-amber-950">Demonstração</span>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-[1400px] px-6 py-6">
        <Routes>
          <Route path="/" element={<Navigate to="/simulador" replace />} />
          <Route path="/simulador" element={<SimuladorPage />} />
          <Route path="/atendimento" element={<AtendimentoPage />} />
          <Route path="/atendimento/:id" element={<AtendimentoPage />} />
          <Route path="/leads" element={<LeadsPage />} />
          <Route path="/conhecimento" element={<ConhecimentoPage />} />
          <Route path="/configuracoes" element={<ConfiguracoesPage />} />
          <Route path="*" element={<Navigate to="/simulador" replace />} />
        </Routes>
      </main>
    </div>
  )
}

function IndicadorAoVivo() {
  const status = useStatusTempoReal()
  const estilo = {
    'ao-vivo': ['bg-emerald-400', 'Ao vivo'],
    conectando: ['bg-amber-300', 'Conectando…'],
    offline: ['bg-red-400', 'Reconectando…'],
    consulta: ['bg-sky-300', 'Atualiza a cada 2s'],
  }[status]
  return (
    <span className="flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1">
      <span className={`h-2 w-2 rounded-full ${estilo[0]} ${status === 'ao-vivo' ? 'animate-pulse' : ''}`} />
      {estilo[1]}
    </span>
  )
}
