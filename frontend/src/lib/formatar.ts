import type { Estado, StatusLead } from './api'

export function hora(iso: string) {
  return new Date(iso).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
}

export function dataHora(iso: string) {
  return new Date(iso).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
}

export function telefone(numero: string) {
  const m = numero.match(/^55(\d{2})(\d{4,5})(\d{4})$/)
  return m ? `(${m[1]}) ${m[2]}-${m[3]}` : numero
}

/** "3 min", "1 h 05 min", "agora" */
export function duracao(segundos: number) {
  if (segundos < 60) return segundos < 10 ? 'agora' : `${Math.floor(segundos)} s`
  const minutos = Math.floor(segundos / 60)
  if (minutos < 60) return `${minutos} min`
  return `${Math.floor(minutos / 60)} h ${String(minutos % 60).padStart(2, '0')} min`
}

export function percentual(valor: number) {
  return `${Math.round(valor * 100)}%`
}

export const ROTULO_ESTADO: Record<Estado, string> = {
  BOT: 'Com a IA',
  FILA: 'Na fila',
  HUMANO: 'Com atendente',
  ENCERRADA: 'Encerrada',
}

export const COR_ESTADO: Record<Estado, string> = {
  BOT: 'bg-sky-100 text-sky-800',
  FILA: 'bg-amber-100 text-amber-900',
  HUMANO: 'bg-emerald-100 text-emerald-800',
  ENCERRADA: 'bg-slate-200 text-slate-600',
}

export const ROTULO_STATUS: Record<StatusLead, string> = {
  NOVO: 'Novo',
  EM_ATENDIMENTO: 'Em atendimento',
  CONVERTIDO: 'Convertido',
  PERDIDO: 'Perdido',
}

export const COR_STATUS: Record<StatusLead, string> = {
  NOVO: 'bg-sky-100 text-sky-800',
  EM_ATENDIMENTO: 'bg-amber-100 text-amber-900',
  CONVERTIDO: 'bg-emerald-100 text-emerald-800',
  PERDIDO: 'bg-slate-200 text-slate-600',
}

export const ROTULO_MOTIVO: Record<string, string> = {
  CLIENTE_PEDIU_HUMANO: 'Cliente pediu atendente',
  IA_SEM_RESPOSTA: 'IA não soube responder',
  CLIENTE_SAIU_DA_FILA: 'Cliente saiu da fila',
  ATENDENTE_ASSUMIU: 'Atendente assumiu',
  ATENDENTE_DEVOLVEU: 'Devolvida para a IA',
  ENCERRADA_PELO_ATENDENTE: 'Atendimento encerrado',
  CLIENTE_VOLTOU: 'Cliente voltou a escrever',
}
