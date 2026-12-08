import { useEffect, useState } from 'react'

/** Relógio que atualiza a cada `ms` (para mostrar há quanto tempo o cliente espera). */
export function useAgora(ms = 1000) {
  const [agora, setAgora] = useState(() => Date.now())
  useEffect(() => {
    const id = window.setInterval(() => setAgora(Date.now()), ms)
    return () => window.clearInterval(id)
  }, [ms])
  return agora
}
