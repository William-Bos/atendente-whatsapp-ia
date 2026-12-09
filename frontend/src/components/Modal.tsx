import { useEffect, type ReactNode } from 'react'
import { IconeFechar } from './Icones'

export function Modal({ titulo, aoFechar, children, rodape, largura = 'max-w-lg' }: {
  titulo: string
  aoFechar: () => void
  children: ReactNode
  rodape?: ReactNode
  largura?: string
}) {
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => e.key === 'Escape' && aoFechar()
    window.addEventListener('keydown', tecla)
    return () => window.removeEventListener('keydown', tecla)
  }, [aoFechar])
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4" onMouseDown={aoFechar}>
      <div
        role="dialog"
        aria-label={titulo}
        className={`entrar flex max-h-[90vh] w-full ${largura} flex-col overflow-hidden rounded-xl bg-white shadow-xl`}
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3">
          <h2 className="font-semibold text-slate-800">{titulo}</h2>
          <button onClick={aoFechar} className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600" aria-label="Fechar">
            <IconeFechar className="h-4 w-4" />
          </button>
        </div>
        <div className="rolagem-fina min-h-0 flex-1 overflow-y-auto px-5 py-4">{children}</div>
        {rodape && <div className="flex justify-end gap-2 border-t border-slate-100 bg-slate-50 px-5 py-3">{rodape}</div>}
      </div>
    </div>
  )
}

export function Botao({
  children,
  onClick,
  carregando,
  tipo = 'normal',
  desativado,
  submit,
  titulo,
}: {
  children: ReactNode
  onClick?: () => void
  carregando?: boolean
  tipo?: 'principal' | 'normal' | 'perigo' | 'discreto'
  desativado?: boolean
  submit?: boolean
  titulo?: string
}) {
  const estilos = {
    principal: 'bg-zap-verde text-white hover:bg-zap-verde-escuro',
    normal: 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-50',
    perigo: 'bg-red-600 text-white hover:bg-red-700',
    discreto: 'text-slate-600 hover:bg-slate-100',
  }[tipo]
  return (
    <button
      type={submit ? 'submit' : 'button'}
      onClick={onClick}
      title={titulo}
      disabled={carregando || desativado}
      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium whitespace-nowrap transition disabled:opacity-50 ${estilos}`}
    >
      {children}
    </button>
  )
}
