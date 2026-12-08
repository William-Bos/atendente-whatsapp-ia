import { Fragment, type ReactNode } from 'react'

/** Renderiza a formatação do WhatsApp: *negrito*, _itálico_, ~riscado~ e quebras de linha. */
export function TextoWhatsApp({ texto }: { texto: string }) {
  return (
    <>
      {texto.split('\n').map((linha, i, linhas) => (
        <Fragment key={i}>
          {formatarLinha(linha)}
          {i < linhas.length - 1 && <br />}
        </Fragment>
      ))}
    </>
  )
}

const PADRAO = /(\*[^*\n]+\*|_[^_\n]+_|~[^~\n]+~)/g

function formatarLinha(linha: string): ReactNode[] {
  return linha.split(PADRAO).map((parte, i) => {
    if (parte.length > 2 && parte.startsWith('*') && parte.endsWith('*'))
      return <strong key={i}>{formatarLinha(parte.slice(1, -1))}</strong>
    if (parte.length > 2 && parte.startsWith('_') && parte.endsWith('_'))
      return <em key={i}>{formatarLinha(parte.slice(1, -1))}</em>
    if (parte.length > 2 && parte.startsWith('~') && parte.endsWith('~'))
      return <s key={i}>{parte.slice(1, -1)}</s>
    return <Fragment key={i}>{parte}</Fragment>
  })
}
