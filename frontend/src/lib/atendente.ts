import { useEffect, useState } from 'react'

/** Atendente escolhido no painel (sem login nesta demonstração), guardado no navegador. */
export function useAtendente(atendentes: string[] | undefined) {
  const [atendente, setAtendente] = useState(() => localStorage.getItem('atendente') ?? '')
  useEffect(() => {
    if (atendentes?.length && !atendentes.includes(atendente)) setAtendente(atendentes[0])
  }, [atendentes, atendente])
  useEffect(() => {
    if (atendente) localStorage.setItem('atendente', atendente)
  }, [atendente])
  return [atendente, setAtendente] as const
}
