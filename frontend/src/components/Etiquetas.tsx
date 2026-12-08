import type { Estado, StatusLead } from '../lib/api'
import { COR_ESTADO, COR_STATUS, ROTULO_ESTADO, ROTULO_STATUS } from '../lib/formatar'

export function EtiquetaEstado({ estado }: { estado: Estado }) {
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-medium whitespace-nowrap ${COR_ESTADO[estado]}`}>
      {ROTULO_ESTADO[estado]}
    </span>
  )
}

export function EtiquetaStatus({ status }: { status: StatusLead }) {
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-medium whitespace-nowrap ${COR_STATUS[status]}`}>
      {ROTULO_STATUS[status]}
    </span>
  )
}

export function Cartao({ titulo, children, acao }: { titulo?: string; children: React.ReactNode; acao?: React.ReactNode }) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
      {titulo && (
        <div className="flex items-center justify-between border-b border-slate-100 px-4 py-2.5">
          <h2 className="text-sm font-semibold text-slate-700">{titulo}</h2>
          {acao}
        </div>
      )}
      {children}
    </section>
  )
}
