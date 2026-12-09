# Atendente de WhatsApp com IA e passagem para humano

> **Projeto de demonstração (portfólio).** As empresas (*Aurora Móveis Planejados*, *Sorriso Pleno Odontologia* e *Morada Nova Imóveis*), os clientes e os dados são fictícios, e o WhatsApp é simulado: nenhuma mensagem sai para o WhatsApp real.

Uma assistente virtual responde os clientes no WhatsApp 24 horas com base na **base de conhecimento** do negócio (perguntas frequentes e documentos como catálogo e políticas), registra cada contato como **lead** (nome, telefone e o que ele procura) e, quando o cliente pede uma pessoa ou a IA não sabe a resposta, coloca a conversa numa **fila** para um atendente humano. O atendente assume pelo painel, conversa em tempo real e devolve o cliente para a IA quando terminar.

O mesmo sistema serve para **qualquer negócio**: na tela de *Configurações* você troca nome, horário, atendentes, o que o cliente procura e o tom de voz da IA, ou aplica um dos **modelos prontos** (móveis planejados, clínica odontológica e imobiliária) com base de conhecimento e conversas de exemplo.

A IA usa modelos **open source (Llama) pela API da Groq**. Sem chave, o projeto roda com uma IA simulada por regras, então dá para testar tudo sem conta nenhuma.

**Demo online:** https://atendente-whatsapp-ia-front.vercel.app (com IA da Groq; o primeiro acesso pode levar alguns segundos)

![Início do painel: resumo do atendimento e guia para testar em 1 minuto](docs/prints/00-inicio.png)

**Como testar:** clique em *Testar como cliente* no menu. O celular abre ao lado do painel: pergunte algo, peça um atendente e veja a conversa chegar em *Conversas*.

## O que mostra

| Problema real de quem atende pelo WhatsApp | Como o projeto resolve |
| --- | --- |
| Perguntas repetidas (prazo, pagamento, garantia) tomam o dia do vendedor | A IA responde com base numa base de conhecimento que o dono edita no painel |
| IA que inventa preço ou condição | A IA só responde com o que a busca achou na base e cita a fonte. Se não souber duas vezes seguidas, chama um humano |
| Dono quer "treinar" a IA sem programador | Base de conhecimento no painel: cola texto ou envia .txt/.md/.pdf e vale na hora |
| Resposta errada que se repete | Atendente marca 👍/👎. A certa vira memória; a errada vira pendência para ensinar |
| Custo de IA com perguntas repetidas | Pergunta parecida com uma já aprovada sai da memória, sem chamar a IA (0 token) |
| Qual modelo usar? | Roteamento (modelo pequeno no simples, grande no difícil) e uma prova que compara os modelos com as respostas aprovadas |
| Cliente que quer falar com gente e fica preso no robô | "Atendente", "consultor", "corretor" ou "recepção" levam direto para a fila, com a posição informada |
| Cliente esperando sem saber se alguém vai responder | Fora do horário, o bot avisa quando o time volta (ex.: "segunda às 9h") |
| Dois vendedores respondendo o mesmo cliente | Só quem assumiu pode responder; "pegar próximo" usa `SELECT ... FOR UPDATE SKIP LOCKED` |
| Contatos que se perdem no celular | Todo cliente vira lead com interesse e status (novo, em atendimento, convertido, perdido) |
| Cada negócio é diferente | Configurações por tela (horário, atendentes, opções do menu, tom de voz) e modelos prontos por nicho |
| Dono sem números | Métricas: leads por dia e por interesse, % resolvido só pela IA, espera média na fila, motivos de transferência |

## Telas

| Testar como cliente, com o painel ao lado | Simulador com o que acontece por trás |
| --- | --- |
| ![Testar como cliente](docs/prints/10-testar-como-cliente.png) | ![Simulador](docs/prints/01-simulador.png) |

| Painel de atendimento em tempo real | IA não sabe e transfere |
| --- | --- |
| ![Painel de atendimento](docs/prints/03-atendimento.png) | ![IA transfere para humano](docs/prints/02-ia-transfere.png) |

| Base de conhecimento: testar a IA e ver a busca | Memória de respostas aprovadas |
| --- | --- |
| ![Base de conhecimento](docs/prints/05-base-conhecimento.png) | ![Memória](docs/prints/06-memoria.png) |

| Leads e métricas | Pendências para ensinar a IA |
| --- | --- |
| ![Leads e métricas](docs/prints/04-leads-metricas.png) | ![Pendências](docs/prints/07-pendencias.png) |
| **Configurações e modelos prontos** | **O mesmo sistema como clínica odontológica** |
| ![Configurações](docs/prints/08-configuracoes.png) | ![Clínica](docs/prints/09-clinica.png) |

## A lógica

### Um sistema, qualquer negócio

Nada do nicho fica no código. O perfil do negócio (tabela `negocio`) guarda nome, segmento, tom de voz, como o atendente se apresenta, horário por dia da semana, atendentes e as opções do que o cliente procura, cada uma com as palavras que a indicam. Menu, mensagens do bot, horário, validação de leads, métricas e as instruções da Groq leem esse perfil.

Um **modelo pronto** (`dominio/modelos_negocio.py`) junta perfil, perguntas frequentes, um documento e o roteiro das conversas de exemplo. Aplicar um modelo troca tudo isso de uma vez e apaga as conversas, os leads e a memória do negócio anterior. Editar só as configurações mantém a base de conhecimento. Os testes rodam os roteiros do simulador nos três modelos, para garantir que cada nicho funciona de ponta a ponta.

### Máquina de estados da conversa

```mermaid
stateDiagram-v2
    [*] --> BOT
    BOT --> FILA: cliente pede atendente<br/>ou IA não sabe 2x
    FILA --> BOT: cliente sai da fila
    FILA --> HUMANO: atendente assume
    BOT --> HUMANO: atendente assume
    HUMANO --> BOT: atendente devolve para a IA
    BOT --> ENCERRADA: encerrar
    FILA --> ENCERRADA: encerrar
    HUMANO --> ENCERRADA: encerrar
    ENCERRADA --> BOT: cliente volta a escrever
```

Cada mudança passa por `validar_transicao` ([`dominio/estados.py`](backend/app/dominio/estados.py)), que confere a dupla *estado de origem → destino* **e o motivo**. Nenhum caminho do código consegue, por exemplo, devolver para a IA uma conversa que ninguém assumiu. Toda transição vira um registro em `evento_conversa`, que é a base das métricas de fila.

### O que acontece com cada mensagem do cliente

1. Acha ou cria a conversa e o lead (o telefone é a chave).
2. Decide quem responde pelo estado:
   - **BOT**: a IA responde. A resposta vem estruturada: intenção (`saudacao`, `responder`, `humano`, `nao_sei`, `despedida`), texto, nome e interesse do cliente.
   - **FILA**: ninguém responde o conteúdo. O bot só lembra a posição na fila, no máximo uma vez a cada 5 minutos.
   - **HUMANO**: o bot fica quieto e a mensagem aparece no painel.
   - **ENCERRADA**: reabre com a IA.
3. Faz o commit e **só depois** publica os eventos no WebSocket, para o painel nunca mostrar algo que deu rollback.

### Base de conhecimento (RAG) sem serviço externo

A IA não é treinada: a cada pergunta, o sistema busca o que a loja sabe sobre o assunto e manda só isso para o modelo.

1. Cada documento é dividido em **trechos por assunto** (parágrafos, ~600 caracteres) em [`servicos/conhecimento.py`](backend/app/servicos/conhecimento.py).
2. Cada trecho ganha um `tsvector` do PostgreSQL com o dicionário `portuguese` (radicais: "parcelas", "parcelar" e "parcelamento" viram a mesma palavra), com o título pesando mais, e um índice **GIN**.
3. A pergunta vira uma consulta com as palavras que importam. Os trechos voltam ordenados por quantas dessas palavras cobrem e por `ts_rank_cd`.
4. A IA recebe as perguntas frequentes e os 3 melhores trechos, responde com base neles e diz a fonte. A IA simulada usa a mesma busca e monta a resposta com as frases mais relevantes do trecho.

### Avaliação, memória e pendências

```
resposta da IA ──👍──▶ memória (pergunta + resposta + fontes)
               └─👎──▶ com correção: a correção vira memória
                       sem correção: pendência "ensine a IA"
cliente pergunta ──▶ memória parecida? (pg_trgm ≥ 0,6) ──sim──▶ responde na hora, sem chamar a IA
                                                     └─não──▶ busca + IA
fonte editada ou apagada ──▶ memórias ligadas a ela ficam inativas (não repete preço velho)
```

### Vários modelos e prova de qualidade

- **Roteamento** ([`ia/fabrica.py`](backend/app/ia/fabrica.py)): pergunta curta e com resposta clara na base vai para o modelo pequeno (`llama-3.1-8b-instant`), o resto para o grande (`llama-3.3-70b-versatile`). Se um falhar, o outro assume; se os dois caírem, o simulado responde.
- **Prova** ([`servicos/prova.py`](backend/app/servicos/prova.py)): as respostas aprovadas viram gabarito. Cada modelo da lista `GROQ_MODELOS_PROVA` responde todas, sem memória e sem reserva, e ganha nota pelo quanto cobre os fatos do gabarito (números e palavras importantes). O placar mostra acertos, tempo médio e tokens por resposta.

### IA atrás de uma interface

```
Atendimento ──▶ ProvedorIA (interface)
                  ├── ProvedorGroq        Llama via API da Groq, resposta em JSON validada
                  ├── ProvedorSimulado    regras e palavras-chave, sem chave de API
                  └── ProvedorComReserva  tenta a Groq; se cair, responde com o simulado
```

O JSON do modelo é validado antes de usar: intenção desconhecida ou resposta vazia vira erro (e cai no simulado), e um `faq_id` ou interesse que não existe é descartado. O WhatsApp segue a mesma ideia: o atendimento só conhece a interface `MensageiroWhatsApp`, e a implementação desta demonstração (`MensageiroSimulado`) grava no banco. Trocar pela API oficial da Meta não mexe nas regras.

## Tecnologias

- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2, Alembic, Pydantic, httpx, pytest, ruff, uv
- **Frontend:** React 18, TypeScript, Vite, TanStack Query, React Router, Tailwind CSS
- **Banco:** PostgreSQL 16
- **Tempo real:** WebSocket (`/api/ws`) com reconexão automática. Em hospedagem serverless (Vercel), o painel consulta a cada 2 s
- **IA:** modelos open source na Groq (Llama 3.1 8B e 3.3 70B no roteamento; GPT-OSS 20B e 120B também na prova, tudo configurável) ou IA simulada
- **Busca:** full-text do PostgreSQL em português (`tsvector` + GIN) e similaridade por trigramas (`pg_trgm`) para a memória
- **Infra:** Docker Compose, GitHub Actions (lint, testes com Postgres e build do frontend) e deploy grátis em Supabase + Vercel ([passo a passo](docs/deploy.md))

## Como rodar

### Com Docker (mais simples)

```bash
cp .env.example .env          # opcional: coloque sua GROQ_API_KEY para usar a IA real
docker compose up --build
```

Abra http://localhost:8080. A API fica em http://localhost:8000 e a documentação interativa em http://localhost:8000/docs.

Para o painel não começar vazio, gere uma semana de conversas fictícias (ou use *Configurações → modelo pronto*, que já gera):

```bash
docker compose exec backend python -m app.popular_demo
```

### Sem Docker (desenvolvimento)

Precisa de Python 3.12+, [uv](https://docs.astral.sh/uv/), Node 22 e um PostgreSQL rodando (o do `docker compose up postgres` serve).

```bash
# backend
cd backend
uv sync
uv run alembic upgrade head
uv run python -m app.popular_demo     # opcional
uv run uvicorn app.main:app --reload  # http://localhost:8000

# frontend (outro terminal)
cd frontend
npm install
npm run dev                           # http://localhost:5173
```

### Online (Supabase + Vercel)

O [passo a passo](docs/deploy.md) coloca a demo no ar de graça: banco no Supabase, num schema próprio (`DATABASE_SCHEMA`) para várias demos dividirem um projeto, e backend e frontend na Vercel.

### Usando a IA da Groq

1. Crie uma chave gratuita em https://console.groq.com/keys
2. Coloque em `GROQ_API_KEY` no `.env` (raiz para Docker, `backend/.env` para rodar com uv)
3. Reinicie o backend. O cabeçalho do painel passa a mostrar `IA: Groq · llama-3.3-70b-versatile`
4. Em *Base de conhecimento → Prova dos modelos*, rode a prova para comparar os modelos

As mensagens aparecem no painel marcadas como `IA · Groq · <modelo>`, `IA · simulada` ou `Memória`, então dá para ver qual modelo respondeu e quando a reserva entrou.

## Testes

```bash
cd backend
uv run pytest      # precisa do Postgres; usa o banco atendente_teste (veja DATABASE_URL em tests/conftest.py)
uv run ruff check .
```

Os 113 testes cobrem as configurações e os três modelos prontos (roteiros do simulador e exemplos de cada nicho), a base de conhecimento (divisão em trechos, busca, envio de .txt e .pdf, reindexação), a memória (aprovar, reaproveitar sem chamar a IA, vencer quando a fonte muda, correções e pendências), o roteamento entre modelos, a prova, a máquina de estados, o horário de atendimento, a IA simulada, o provedor da Groq (com HTTP falso: formato da requisição, validação da resposta, fallback), os fluxos completos pela API (fila, posição, assumir, conflito entre atendentes, devolver, encerrar e reabrir), as métricas e o WebSocket.

## API principal

| Método | Rota | O que faz |
| --- | --- | --- |
| `POST` | `/api/simulador/mensagens` | Mensagem do cliente (`{telefone, nome?, texto}` ou `{telefone, opcaoId}`). Devolve as respostas do bot |
| `GET` | `/api/simulador/conversas/{telefone}` | Conversa do telefone com mensagens e transições |
| `DELETE` | `/api/simulador/conversas/{telefone}` | Recomeça a demonstração daquele cliente |
| `GET` | `/api/conversas?estado=FILA` | Lista para o painel (fila primeiro, por ordem de chegada) |
| `POST` | `/api/conversas/{id}/assumir` | Atendente assume (`409` se outro já assumiu) |
| `POST` | `/api/conversas/proxima/assumir` | Pega quem espera há mais tempo |
| `POST` | `/api/conversas/{id}/mensagens` | Resposta do atendente (só quem assumiu) |
| `POST` | `/api/conversas/{id}/devolver` | Devolve para a IA |
| `POST` | `/api/conversas/{id}/encerrar` | Encerra o atendimento |
| `GET/PATCH` | `/api/leads`, `/api/leads/{id}` | Leads e mudança de status |
| `GET` | `/api/metricas` | Números do painel |
| `GET/POST/PUT/DELETE` | `/api/faqs` | Perguntas frequentes |
| `GET/POST/PATCH/DELETE` | `/api/treinamento/documentos` (+ `/arquivo`) | Documentos da base de conhecimento |
| `POST` | `/api/treinamento/testar` | Pergunta de teste: resposta, origem e trechos encontrados |
| `POST` | `/api/conversas/{id}/mensagens/{mid}/avaliar` | 👍/👎 numa resposta da IA |
| `GET/PATCH/DELETE` | `/api/treinamento/memoria` | Respostas aprovadas |
| `GET/POST` | `/api/treinamento/pendentes` (`/{id}/ensinar`) | Perguntas para ensinar |
| `POST/GET` | `/api/prova/rodar`, `/api/prova/ultima` | Prova de qualidade dos modelos |
| `WS` | `/api/ws` | Eventos: `mensagem`, `conversa`, `lead`, `conversa_removida` |

## Estrutura

```
backend/app/
  dominio/        estados da conversa, horário, leads, perfil do negócio e modelos prontos
  ia/             interface, provedor Groq, provedor simulado, fallback
  whatsapp/       interface MensageiroWhatsApp + implementação simulada
  servicos/       atendimento (regras), conhecimento (busca), memória, prova e métricas
  rotas/          endpoints FastAPI e WebSocket
  popular_demo.py gera conversas fictícias
backend/migracoes/  Alembic: esquema e base de conhecimento inicial
frontend/src/
  pages/          Início, Conversas, Contatos, Base de conhecimento, Configurações, Simulador
  components/     celular do simulador, avaliação 👍/👎, abas da base de conhecimento
  lib/            cliente da API, tempo real, formatação
docs/prints/      prints do README (gerados com Playwright: gerar-prints.mjs)
docs/deploy.md    demo online no Supabase + Vercel
```

## Próximos passos (fora desta demonstração)

- `MensageiroCloudApi` + webhook da API oficial do WhatsApp (Meta)
- Login dos atendentes e permissões
- Envio do lead para um CRM (RD Station, Pipedrive) por webhook
