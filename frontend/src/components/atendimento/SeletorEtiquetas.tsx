import { useEffect, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, type Etiqueta } from '../../lib/api'
import { COR } from '../../lib/formatar'
import { ChipCor } from '../Etiquetas'
import { IconeEtiqueta } from '../Icones'

export function SeletorEtiquetas({ conversaId, atuais }: { conversaId: number; atuais: Etiqueta[] }) {
  const queryClient = useQueryClient()
  const todas = useQuery({ queryKey: ['etiquetas'], queryFn: api.etiquetas })
  const [aberto, setAberto] = useState(false)
  const caixa = useRef<HTMLDivElement>(null)
  const salvar = useMutation({
    mutationFn: (ids: number[]) => api.etiquetarConversa(conversaId, ids),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['conversa', conversaId] })
      queryClient.invalidateQueries({ queryKey: ['conversas'] })
    },
  })
  useEffect(() => {
    if (!aberto) return
    const fora = (e: MouseEvent) => !caixa.current?.contains(e.target as Node) && setAberto(false)
    document.addEventListener('mousedown', fora)
    return () => document.removeEventListener('mousedown', fora)
  }, [aberto])

  const ids = atuais.map((e) => e.id)
  const alternar = (id: number) => salvar.mutate(ids.includes(id) ? ids.filter((x) => x !== id) : [...ids, id])

  return (
    <div className="relative flex flex-wrap items-center gap-1" ref={caixa}>
      {atuais.map((e) => (
        <ChipCor key={e.id} nome={e.nome} cor={e.cor} />
      ))}
      <button
        onClick={() => setAberto(!aberto)}
        className="inline-flex items-center gap-1 rounded-full border border-dashed border-slate-300 px-2 py-0.5 text-xs text-slate-500 hover:border-slate-400 hover:text-slate-700"
      >
        <IconeEtiqueta className="h-3.5 w-3.5" />
        {atuais.length ? 'Editar' : 'Etiquetar'}
      </button>
      {aberto && (
        <div className="absolute top-full left-0 z-20 mt-1 w-56 rounded-lg bg-white py-1 text-sm shadow-lg ring-1 ring-black/5">
          {todas.data?.map((e) => (
            <label key={e.id} className="flex cursor-pointer items-center gap-2 px-3 py-1.5 hover:bg-slate-50">
              <input type="checkbox" checked={ids.includes(e.id)} onChange={() => alternar(e.id)} className="accent-zap-verde" />
              <span className={`h-2.5 w-2.5 rounded-full ${COR[e.cor].ponto}`} />
              {e.nome}
            </label>
          ))}
          {todas.data?.length === 0 && <p className="px-3 py-2 text-xs text-slate-500">Nenhuma etiqueta cadastrada.</p>}
        </div>
      )}
    </div>
  )
}
