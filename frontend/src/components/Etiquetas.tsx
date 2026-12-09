import type { Cor, Estado, FilaResumo, StatusAtendente, StatusLead } from '../lib/api'
import {
  COR,
  COR_ESTADO,
  COR_STATUS,
  corDaPessoa,
  iniciais,
  PONTO_STATUS,
  ROTULO_ESTADO,
  ROTULO_STATUS,
  ROTULO_STATUS_ATENDENTE,
} from '../lib/formatar'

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

export function ChipCor({ nome, cor, pequeno }: { nome: string; cor: Cor; pequeno?: boolean }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full font-medium whitespace-nowrap ring-1 ring-inset ${COR[cor].chip} ${
        pequeno ? 'px-1.5 py-px text-[10px]' : 'px-2 py-0.5 text-xs'
      }`}
    >
      {nome}
    </span>
  )
}

export function ChipFila({ fila, pequeno }: { fila: FilaResumo; pequeno?: boolean }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md font-medium whitespace-nowrap text-slate-700 ring-1 ring-slate-200 ring-inset ${
        pequeno ? 'px-1.5 py-px text-[10px]' : 'px-2 py-0.5 text-xs'
      }`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${COR[fila.cor].ponto}`} />
      {fila.nome}
    </span>
  )
}

export function Avatar({ id, nome, status, tamanho = 'md' }: { id: number; nome: string; status?: StatusAtendente; tamanho?: 'sm' | 'md' }) {
  const medida = tamanho === 'sm' ? 'h-6 w-6 text-[10px]' : 'h-8 w-8 text-xs'
  return (
    <span className="relative inline-flex shrink-0" title={status ? `${nome} · ${ROTULO_STATUS_ATENDENTE[status]}` : nome}>
      <span className={`flex items-center justify-center rounded-full font-semibold text-white ${medida} ${corDaPessoa(id)}`}>
        {iniciais(nome)}
      </span>
      {status && (
        <span className={`absolute -right-0.5 -bottom-0.5 h-2.5 w-2.5 rounded-full ring-2 ring-white ${PONTO_STATUS[status]}`} />
      )}
    </span>
  )
}
