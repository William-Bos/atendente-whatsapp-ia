import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../lib/api'
import { useTesteCliente } from '../../lib/testeCliente'
import { Celular } from '../Celular'
import { IconeFechar } from '../Icones'

/**
 * Celular na lateral de qualquer tela: a pessoa conversa como cliente e vê o
 * painel reagir ao mesmo tempo, que é o momento que mostra o valor do sistema.
 */
export function GavetaCliente() {
  const { aberto, fechar } = useTesteCliente()
  const config = useQuery({ queryKey: ['config'], queryFn: api.config, staleTime: Infinity })
  const [indice, setIndice] = useState(0)
  const [sugestao, setSugestao] = useState<{ texto: string; id: number } | null>(null)
  const clientes = config.data?.clientesExemplo ?? []
  const ativo = clientes[indice]

  if (!aberto) return null

  return (
    <aside
      className="fixed inset-y-0 right-0 z-40 flex w-full max-w-[400px] flex-col border-l border-slate-200 bg-white shadow-2xl"
      aria-label="Testar como cliente"
    >
      <div className="flex items-start justify-between gap-2 border-b border-slate-100 px-4 py-3">
        <div>
          <h2 className="font-semibold">Testar como cliente</h2>
          <p className="text-xs text-slate-500">Converse como se fosse um cliente e veja o painel reagir ao lado.</p>
        </div>
        <button onClick={fechar} className="rounded-md p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700" aria-label="Fechar">
          <IconeFechar />
        </button>
      </div>

      <div className="flex gap-1.5 overflow-x-auto px-4 pt-3">
        {clientes.map((c, i) => (
          <button
            key={c.telefone}
            onClick={() => setIndice(i)}
            className={`shrink-0 rounded-full border px-3 py-1 text-xs ${
              i === indice ? 'border-zap-verde bg-emerald-50 font-medium text-zap-verde-escuro' : 'border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
            title={c.roteiro}
          >
            {c.nome.split(' ')[0]}
          </button>
        ))}
      </div>
      {ativo && (
        <div className="flex flex-wrap gap-1 px-4 pt-2 pb-3">
          {ativo.sugestoes.map((s) => (
            <button
              key={s}
              onClick={() => setSugestao({ texto: s, id: Date.now() })}
              className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-600 hover:bg-emerald-50 hover:text-zap-verde-escuro"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      <div className="min-h-0 flex-1 border-t border-slate-100">
        {ativo && (
          <Celular
            key={`${config.data?.modeloNegocio}-${ativo.telefone}`}
            telefone={ativo.telefone}
            nomeCliente={ativo.nome}
            nomeLoja={config.data?.nomeLoja ?? ''}
            textoSugerido={sugestao}
          />
        )}
      </div>
    </aside>
  )
}
