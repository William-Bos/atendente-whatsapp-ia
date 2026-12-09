import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api, sessao, type Atendente } from './api'

type Contexto = {
  token: string | null
  usuario: Atendente | undefined
  gestor: boolean
  entrar: (email: string, senha: string) => Promise<void>
  sair: () => Promise<void>
}

const Ctx = createContext<Contexto | null>(null)

/** Login do painel: guarda o token no navegador e sabe quem está usando (nome, papel, filas, status). */
export function ProvedorSessao({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [token, setToken] = useState(sessao.token)
  const eu = useQuery({ queryKey: ['eu'], queryFn: api.eu, enabled: !!token, staleTime: 30_000 })

  useEffect(() => {
    const encerrada = () => {
      setToken(null)
      queryClient.clear()
    }
    window.addEventListener('sessao-encerrada', encerrada)
    return () => window.removeEventListener('sessao-encerrada', encerrada)
  }, [queryClient])

  const entrar = useCallback(
    async (email: string, senha: string) => {
      const r = await api.entrar(email, senha)
      sessao.guardar(r.token)
      queryClient.clear()
      queryClient.setQueryData(['eu'], r.atendente)
      setToken(r.token)
    },
    [queryClient],
  )

  const sair = useCallback(async () => {
    await api.sair().catch(() => undefined)
    sessao.limpar()
  }, [])

  return (
    <Ctx.Provider value={{ token, usuario: eu.data, gestor: eu.data?.papel === 'GESTOR', entrar, sair }}>
      {children}
    </Ctx.Provider>
  )
}

export function useSessao() {
  const ctx = useContext(Ctx)
  if (!ctx) throw new Error('useSessao fora do ProvedorSessao')
  return ctx
}
