import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'

type Status = 'conectando' | 'ao-vivo' | 'offline'
const Contexto = createContext<Status>('conectando')

/**
 * Abre um WebSocket com o backend e, a cada evento (mensagem nova, conversa mudou
 * de estado, lead atualizado), manda o TanStack Query buscar de novo só o que mudou.
 * Se a conexão cair, tenta de novo com espera crescente (1s, 2s, 4s... até 15s).
 */
export function ProvedorTempoReal({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [status, setStatus] = useState<Status>('conectando')
  const tentativas = useRef(0)

  useEffect(() => {
    let ws: WebSocket | null = null
    let timer: number | undefined
    let ativo = true

    function conectar() {
      const protocolo = location.protocol === 'https:' ? 'wss' : 'ws'
      ws = new WebSocket(`${protocolo}://${location.host}/api/ws`)
      ws.onopen = () => {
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
          queryClient.invalidateQueries({ queryKey: ['conversa', evento.conversa.id] })
          queryClient.invalidateQueries({ queryKey: ['simulador', evento.conversa.telefone] })
          queryClient.invalidateQueries({ queryKey: ['leads'] })
          queryClient.invalidateQueries({ queryKey: ['metricas'] })
        } else {
          queryClient.invalidateQueries()
        }
      }
      ws.onclose = () => {
        if (!ativo) return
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
  }, [queryClient])

  return <Contexto.Provider value={status}>{children}</Contexto.Provider>
}

export const useStatusTempoReal = () => useContext(Contexto)
