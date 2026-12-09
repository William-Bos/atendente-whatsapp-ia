/** Ícones de traço (24x24), no estilo do restante do painel. */
type Props = { className?: string }

function Icone({ className = 'h-5 w-5', children }: Props & { children: React.ReactNode }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden>
      {children}
    </svg>
  )
}

export const IconeInicio = (p: Props) => (
  <Icone {...p}><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" /></Icone>
)
export const IconeConversas = (p: Props) => (
  <Icone {...p}><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" /><path d="M8.5 11h7M8.5 14h4" /></Icone>
)
export const IconeContatos = (p: Props) => (
  <Icone {...p}><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0" /><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18.5 20a6.5 6.5 0 0 0-3-5.5" /></Icone>
)
export const IconeTreinar = (p: Props) => (
  <Icone {...p}><path d="M12 3 2.5 8 12 13l9.5-5z" /><path d="M6 10.2V15c0 1.7 2.7 3.5 6 3.5s6-1.8 6-3.5v-4.8" /><path d="M21.5 8v6" /></Icone>
)
export const IconeConfig = (p: Props) => (
  <Icone {...p}><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z" /></Icone>
)
export const IconeCelular = (p: Props) => (
  <Icone {...p}><rect x="6" y="2.5" width="12" height="19" rx="2.5" /><path d="M10.5 18.5h3" /></Icone>
)
export const IconeFechar = (p: Props) => (
  <Icone {...p}><path d="M6 6l12 12M18 6 6 18" /></Icone>
)
export const IconeSeta = (p: Props) => (
  <Icone {...p}><path d="M5 12h14M13 6l6 6-6 6" /></Icone>
)
export const IconeEquipe = (p: Props) => (
  <Icone {...p}><circle cx="8" cy="8" r="3" /><circle cx="17" cy="9.5" r="2.5" /><path d="M2.5 19a5.5 5.5 0 0 1 11 0M14 19a4 4 0 0 1 7.5-1.8" /></Icone>
)
export const IconeTransferir = (p: Props) => (
  <Icone {...p}><path d="M4 8h13l-3.5-3.5M20 16H7l3.5 3.5" /></Icone>
)
export const IconeNota = (p: Props) => (
  <Icone {...p}><path d="M5 3.5h10l4 4V20a.5.5 0 0 1-.5.5h-13A.5.5 0 0 1 5 20z" /><path d="M14.5 3.5V8h4.5M8.5 12.5h7M8.5 16h5" /></Icone>
)
export const IconeEtiqueta = (p: Props) => (
  <Icone {...p}><path d="M3.5 12.6V4.5a1 1 0 0 1 1-1h8.1a1 1 0 0 1 .7.3l7.4 7.4a1 1 0 0 1 0 1.4l-8.1 8.1a1 1 0 0 1-1.4 0l-7.4-7.4a1 1 0 0 1-.3-.7z" /><circle cx="8.5" cy="8.5" r="1.5" /></Icone>
)
export const IconeBusca = (p: Props) => (
  <Icone {...p}><circle cx="11" cy="11" r="6.5" /><path d="m20 20-4.2-4.2" /></Icone>
)
export const IconeAgenda = (p: Props) => (
  <Icone {...p}><rect x="3.5" y="5" width="17" height="15.5" rx="2" /><path d="M3.5 10h17M8 3v4M16 3v4" /><path d="M8 14h2M14 14h2M8 17.5h2" /></Icone>
)
