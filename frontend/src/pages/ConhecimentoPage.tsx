import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import { AbaTestar } from '../components/conhecimento/AbaTestar'
import { AbaPerguntas } from '../components/conhecimento/AbaPerguntas'
import { AbaDocumentos } from '../components/conhecimento/AbaDocumentos'
import { AbaMemoria } from '../components/conhecimento/AbaMemoria'
import { AbaPendencias } from '../components/conhecimento/AbaPendencias'
import { AbaOrientacoes } from '../components/conhecimento/AbaOrientacoes'
import { AbaDesempenho } from '../components/conhecimento/AbaDesempenho'
import { AbaProva } from '../components/conhecimento/AbaProva'

const ABAS = [
  { id: 'desempenho', rotulo: 'Desempenho', Componente: AbaDesempenho },
  { id: 'testar', rotulo: 'Testar a IA', Componente: AbaTestar },
  { id: 'pendencias', rotulo: 'Sem resposta', Componente: AbaPendencias },
  { id: 'perguntas', rotulo: 'Perguntas frequentes', Componente: AbaPerguntas },
  { id: 'documentos', rotulo: 'Documentos', Componente: AbaDocumentos },
  { id: 'orientacoes', rotulo: 'Orientações', Componente: AbaOrientacoes },
  { id: 'memoria', rotulo: 'Respostas aprovadas', Componente: AbaMemoria },
  { id: 'prova', rotulo: 'Comparar modelos', Componente: AbaProva },
]

export function ConhecimentoPage() {
  const [params, setParams] = useSearchParams()
  const [infoAberta, setInfoAberta] = useState(false)
  const pendentes = useQuery({ queryKey: ['pendentes'], queryFn: api.pendentes })
  const atual = ABAS.find((a) => a.id === params.get('aba')) ?? ABAS[0]

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <h1 className="text-xl font-semibold">Base de conhecimento</h1>
        <button
          onClick={() => setInfoAberta(!infoAberta)}
          aria-expanded={infoAberta}
          aria-label="O que é a base de conhecimento"
          title="O que é a base de conhecimento?"
          className={`flex h-6 w-6 items-center justify-center rounded-full border text-sm font-semibold italic transition ${
            infoAberta ? 'border-zap-verde bg-zap-verde text-white' : 'border-slate-300 bg-white text-slate-500 hover:border-zap-verde hover:text-zap-verde'
          }`}
        >
          i
        </button>
      </div>

      <p className="-mt-2 text-sm text-slate-500">
        Tudo o que a IA sabe e como ela deve agir: perguntas frequentes, documentos e orientações da equipe. O que você ensina aqui vale na hora, sem programador.
      </p>

      {infoAberta && <Explicacao onFechar={() => setInfoAberta(false)} />}

      <nav className="flex flex-wrap gap-1 border-b border-slate-200">
        {ABAS.map((a) => (
          <button
            key={a.id}
            onClick={() => setParams({ aba: a.id })}
            className={`-mb-px flex items-center gap-1.5 border-b-2 px-3 py-2 text-sm font-medium transition ${
              a.id === atual.id ? 'border-zap-verde text-zap-verde' : 'border-transparent text-slate-500 hover:text-slate-800'
            }`}
          >
            {a.rotulo}
            {a.id === 'pendencias' && !!pendentes.data?.length && (
              <span className="rounded-full bg-amber-300 px-1.5 text-xs font-bold text-amber-950">{pendentes.data.length}</span>
            )}
          </button>
        ))}
      </nav>

      <atual.Componente />
    </div>
  )
}

function Explicacao({ onFechar }: { onFechar: () => void }) {
  const passos = [
    ['🔎', 'Busca', 'A cada pergunta, o sistema procura nas perguntas frequentes e nos documentos os trechos que falam do assunto (busca em português no PostgreSQL, que entende “parcelar” e “parcelamento” como a mesma coisa).'],
    ['🤖', 'Resposta', 'Só esses trechos vão para a IA, que responde com base neles e diz a fonte. Se nada falar do assunto, ela não inventa: pede para reformular e depois chama alguém do time.'],
    ['🧭', 'Orientações', 'Regras de conduta da equipe (ex.: nunca dar diagnóstico) vão junto em toda resposta. Com palavras-gatilho, mandam a conversa direto para a fila certa. Nascem como rascunho e só valem depois de publicadas.'],
    ['👍', 'Avaliação', 'No painel de atendimento ou em “Testar a IA”, marque se a resposta está certa. Errada? Escreva a certa, ou ela vai para “Sem resposta”.'],
    ['🧠', 'Memória', 'Respostas aprovadas são reaproveitadas para perguntas parecidas, sem chamar a IA: resposta na hora e zero token. Se a fonte mudar, a memória vence.'],
    ['🏆', 'Comparar modelos', 'Avançado: as respostas aprovadas viram gabarito para comparar os modelos da Groq e ver qual acerta mais, mais rápido e gastando menos.'],
  ]
  return (
    <div className="entrar rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 text-sm">
      <div className="mb-3 flex items-start justify-between gap-4">
        <p className="max-w-3xl text-slate-700">
          <strong>A base de conhecimento é tudo o que a assistente sabe sobre o seu negócio.</strong> A IA não é treinada do zero:
          ela consulta esta base a cada pergunta (a técnica se chama RAG). Para ensinar algo novo, basta adicionar aqui,
          e vale na hora, sem retreinar nada.
        </p>
        <button onClick={onFechar} className="text-slate-500" aria-label="Fechar explicação">
          ✕
        </button>
      </div>
      <ol className="grid gap-3 md:grid-cols-3 xl:grid-cols-6">
        {passos.map(([icone, titulo, texto], i) => (
          <li key={titulo} className="rounded-lg bg-white p-3 shadow-sm">
            <div className="mb-1 font-semibold">
              {icone} {i + 1}. {titulo}
            </div>
            <p className="text-xs text-slate-600">{texto}</p>
          </li>
        ))}
      </ol>
    </div>
  )
}
