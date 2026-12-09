import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { App } from './App'
import { ProvedorTempoReal } from './lib/tempoReal'
import { ProvedorTesteCliente } from './lib/testeCliente'
import { ProvedorSessao } from './lib/sessao'
import './index.css'

const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false, retry: 1 } },
})

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <ProvedorSessao>
        <ProvedorTempoReal>
          <ProvedorTesteCliente>
            <BrowserRouter>
              <App />
            </BrowserRouter>
          </ProvedorTesteCliente>
        </ProvedorTempoReal>
      </ProvedorSessao>
    </QueryClientProvider>
  </React.StrictMode>,
)
