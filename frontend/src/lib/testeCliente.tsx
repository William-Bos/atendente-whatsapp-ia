import { createContext, useContext, useState, type ReactNode } from 'react'

/** Abre e fecha a gaveta "Testar como cliente" de qualquer tela. */
const Contexto = createContext<{ aberto: boolean; abrir: () => void; fechar: () => void }>({
  aberto: false,
  abrir: () => {},
  fechar: () => {},
})

export function ProvedorTesteCliente({ children }: { children: ReactNode }) {
  const [aberto, setAberto] = useState(false)
  return (
    <Contexto.Provider value={{ aberto, abrir: () => setAberto(true), fechar: () => setAberto(false) }}>
      {children}
    </Contexto.Provider>
  )
}

export const useTesteCliente = () => useContext(Contexto)
