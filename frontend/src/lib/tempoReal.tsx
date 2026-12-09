import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { useSessao } from './sessao'

type Status = 'conectando' | 'ao-vivo' | 'offline' | 'consulta'
const Contexto = createContext<Status>('conectando')

/**
 * Abre um WebSocket com o backend e, a cada evento (mensagem nova, conversa mudou
 * de estado, lead atualizado), manda o TanStack Query buscar de novo só o que mudou.
 * Se a conexão cair, tenta de novo com espera crescente (1s, 2s, 4s... até 15s).
 *
 * Onde não existe WebSocket (hospedagem serverless, como a Vercel), depois de
 * 3 tentativas sem nunca conectar o painel passa a consultar a cada 2 segundos.
 * Na Vercel (ou com `VITE_TEMPO_REAL=consulta`) já começa consultando, sem tentar o WebSocket.
 */
const SO_CONSULTA = import.meta.env.VITE_TEMPO_REAL === 'consulta' || location.hostname.endsWith('.vercel.app')
const INTERVALO_CONSULTA = 2000
export function ProvedorTempoReal({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const { token } = useSessao()
  const [status, setStatus] = useState<Status>('conectando')
  const tentativas = useRef(0)

  useEffect(() => {
    if (status !== 'consulta') return
    queryClient.setDefaultOptions({ queries: { refetchInterval: INTERVALO_CONSULTA } })
    queryClient.invalidateQueries()
  }, [status, queryClient])

  useEffect(() => {
    if (SO_CONSULTA) {
      setStatus('consulta')
      return
    }
    if (!token) return
    let ws: WebSocket | null = null
    let conectouAlgumaVez = false
    let timer: number | undefined
    let ativo = true

    function conectar() {
      const protocolo = location.protocol === 'https:' ? 'wss' : 'ws'
      ws = new WebSocket(`${protocolo}://${location.host}/api/ws?token=${encodeURIComponent(token!)}`)
      ws.onopen = () => {
        conectouAlgumaVez = true
        tentativas.current = 0
        setStatus('ao-vivo')
        queryClient.invalidateQueries() // pode ter perdido eventos enquanto estava fora
      }
      ws.onmessage = (e) => {
        const evento = JSON.parse(e.data)
        if (evento.tipo === 'mensagem') {
          queryClient.invalidateQueries({ queryKey: ['conversa', evento.mensagem.conversaId] })
          if (evento.telefone) queryClient.invalidateQueries({ queryKey: ['simulador', evento.telefone] })
        } else if (evento.tipo === 'conversa') {
          queryClient.invalidateQueries({ queryKey: ['conversas'] })
          queryClient.invalidateQueries({ queryKey: ['contagem'] })
          queryClient.invalidateQueries({ queryKey: ['conversa', evento.conversa.id] })
          queryClient.invalidateQueries({ queryKey: ['simulador', evento.conversa.telefone] })
          queryClient.invalidateQueries({ queryKey: ['leads'] })
          queryClient.invalidateQueries({ queryKey: ['metricas'] })
        } else if (evento.tipo === 'agenda') {
          queryClient.invalidateQueries({ queryKey: ['agenda'] })
        } else if (evento.tipo === 'equipe') {
          for (const chave of ['equipe', 'filas', 'eu', 'contagem']) queryClient.invalidateQueries({ queryKey: [chave] })
        } else {
          queryClient.invalidateQueries()
        }
      }
      ws.onclose = () => {
        if (!ativo) return
        if (!conectouAlgumaVez && tentativas.current >= 2) {
          setStatus('consulta') // servidor sem WebSocket: segue consultando
          return
        }
        setStatus('offline')
        const espera = Math.min(15000, 1000 * 2 ** tentativas.current++)
        timer = window.setTimeout(conectar, espera)
      }
    }

    conectar()
    return () => {
      ativo = false
      window.clearTimeout(timer)
      ws?.close()
    }
  }, [queryClient, token])

  return <Contexto.Provider value={status}>{children}</Contexto.Provider>
}

export const useStatusTempoReal = () => useContext(Contexto)
