import type { Cor, Estado, StatusAtendente, StatusLead } from './api'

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
  ATENDENTE_ASSUMIU: 'Assumiu a conversa',
  ATENDENTE_DEVOLVEU: 'Devolvida para a IA',
  ENCERRADA_PELO_ATENDENTE: 'Atendimento encerrado',
  CLIENTE_VOLTOU: 'Cliente voltou a escrever',
  DISTRIBUIDA: 'Distribuída automaticamente',
  TRANSFERIDA_FILA: 'Transferida de fila',
  TRANSFERIDA_ATENDENTE: 'Transferida para outra pessoa',
  ENCAMINHADA_PELA_IA: 'IA encaminhou pela orientação',
}

/** Classes de cada cor das filas e etiquetas: fundo suave + texto, e a bolinha. */
export const COR: Record<Cor, { chip: string; ponto: string }> = {
  azul: { chip: 'bg-sky-100 text-sky-800 ring-sky-200', ponto: 'bg-sky-500' },
  verde: { chip: 'bg-emerald-100 text-emerald-800 ring-emerald-200', ponto: 'bg-emerald-500' },
  ambar: { chip: 'bg-amber-100 text-amber-900 ring-amber-200', ponto: 'bg-amber-500' },
  vermelho: { chip: 'bg-red-100 text-red-800 ring-red-200', ponto: 'bg-red-500' },
  roxo: { chip: 'bg-violet-100 text-violet-800 ring-violet-200', ponto: 'bg-violet-500' },
  rosa: { chip: 'bg-pink-100 text-pink-800 ring-pink-200', ponto: 'bg-pink-500' },
  ciano: { chip: 'bg-cyan-100 text-cyan-800 ring-cyan-200', ponto: 'bg-cyan-500' },
  cinza: { chip: 'bg-slate-100 text-slate-700 ring-slate-200', ponto: 'bg-slate-400' },
}
export const CORES = Object.keys(COR) as Cor[]

export const ROTULO_STATUS_ATENDENTE: Record<StatusAtendente, string> = {
  ONLINE: 'Disponível',
  PAUSA: 'Em pausa',
  OFFLINE: 'Offline',
}
export const PONTO_STATUS: Record<StatusAtendente, string> = {
  ONLINE: 'bg-emerald-500',
  PAUSA: 'bg-amber-400',
  OFFLINE: 'bg-slate-400',
}

export function iniciais(nome: string) {
  const partes = nome.replace(/^(Dra?\.)\s+/, '').split(/\s+/)
  return ((partes[0]?.[0] ?? '') + (partes.length > 1 ? partes[partes.length - 1][0] : '')).toUpperCase()
}

/** Cor fixa por pessoa (sempre a mesma para o mesmo id). */
export function corDaPessoa(id: number) {
  const cores = ['bg-sky-600', 'bg-violet-600', 'bg-rose-600', 'bg-amber-600', 'bg-teal-600', 'bg-indigo-600']
  return cores[id % cores.length]
}
