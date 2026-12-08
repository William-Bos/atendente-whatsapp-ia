# Atendente de WhatsApp com IA e passagem para humano

> **Projeto de demonstração (portfólio).** A loja *Aurora Móveis Planejados*, os clientes e os dados são fictícios, e o WhatsApp é simulado: nenhuma mensagem sai para o WhatsApp real.

Uma assistente virtual responde os clientes no WhatsApp 24 horas com base nas perguntas frequentes da loja, registra cada contato como **lead** (nome, telefone e ambiente de interesse) e, quando o cliente pede uma pessoa ou a IA não sabe a resposta, coloca a conversa numa **fila** para um atendente humano. O atendente assume pelo painel, conversa em tempo real e devolve o cliente para a IA quando terminar.

A IA usa modelos **open source (Llama) pela API da Groq**. Sem chave, o projeto roda com uma IA simulada por regras, então dá para testar tudo sem conta nenhuma.

![Simulador de WhatsApp com o painel "por trás da conversa"](docs/prints/01-simulador.png)

## O que mostra

| Problema real de quem atende pelo WhatsApp | Como o projeto resolve |
| --- | --- |
| Perguntas repetidas (prazo, pagamento, garantia) tomam o dia do vendedor | A IA responde com base numa base de conhecimento que o dono edita no painel |
| IA que inventa preço ou condição | A IA só responde o que está na base. Se não souber duas vezes seguidas, chama um humano |
| Cliente que quer falar com gente e fica preso no robô | "Atendente", "consultor" ou "vendedor" levam direto para a fila, com a posição informada |
| Cliente esperando sem saber se alguém vai responder | Fora do horário, o bot avisa quando o time volta (ex.: "segunda às 9h") |
| Dois vendedores respondendo o mesmo cliente | Só quem assumiu pode responder; "pegar próximo" usa `SELECT ... FOR UPDATE SKIP LOCKED` |
| Contatos que se perdem no celular | Todo cliente vira lead com interesse e status (novo, em atendimento, convertido, perdido) |
| Dono sem números | Métricas: leads por dia e por ambiente, % resolvido só pela IA, espera média na fila, motivos de transferência |

## Telas

| Painel de atendimento em tempo real | IA não sabe e transfere |
| --- | --- |
| ![Painel de atendimento](docs/prints/03-atendimento.png) | ![IA transfere para humano](docs/prints/02-ia-transfere.png) |

| Leads e métricas | Base de conhecimento |
| --- | --- |
| ![Leads e métricas](docs/prints/04-leads-metricas.png) | ![Base de conhecimento](docs/prints/05-base-conhecimento.png) |

## A lógica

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
- **Tempo real:** WebSocket (`/api/ws`) com reconexão automática
- **IA:** Groq (`llama-3.3-70b-versatile` por padrão, configurável) ou IA simulada
- **Infra:** Docker Compose e GitHub Actions (lint, testes com Postgres e build do frontend)

## Como rodar

### Com Docker (mais simples)

```bash
cp .env.example .env          # opcional: coloque sua GROQ_API_KEY para usar a IA real
docker compose up --build
```

Abra http://localhost:8080. A API fica em http://localhost:8000 e a documentação interativa em http://localhost:8000/docs.

Para o painel não começar vazio, gere uma semana de conversas fictícias:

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

### Usando a IA da Groq

1. Crie uma chave gratuita em https://console.groq.com/keys
2. Coloque em `GROQ_API_KEY` no `.env` (raiz para Docker, `backend/.env` para rodar com uv)
3. Reinicie o backend. O cabeçalho do painel passa a mostrar `IA: Groq · llama-3.3-70b-versatile`

As mensagens da IA aparecem no painel marcadas como `IA · Groq` ou `IA · simulada`, então dá para ver quando o fallback entrou.

## Testes

```bash
cd backend
uv run pytest      # precisa do Postgres; usa o banco atendente_teste (veja DATABASE_URL em tests/conftest.py)
uv run ruff check .
```

Os 64 testes cobrem a máquina de estados, o horário de atendimento, a IA simulada, o provedor da Groq (com HTTP falso: formato da requisição, validação da resposta, fallback), os fluxos completos pela API (fila, posição, assumir, conflito entre atendentes, devolver, encerrar e reabrir), as métricas e o WebSocket.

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
| `GET/POST/PUT/DELETE` | `/api/faqs` | Base de conhecimento |
| `WS` | `/api/ws` | Eventos: `mensagem`, `conversa`, `lead`, `conversa_removida` |

## Estrutura

```
backend/app/
  dominio/        estados da conversa, horário de atendimento, leads
  ia/             interface, provedor Groq, provedor simulado, fallback
  whatsapp/       interface MensageiroWhatsApp + implementação simulada
  servicos/       atendimento (regras) e métricas
  rotas/          endpoints FastAPI e WebSocket
  popular_demo.py gera conversas fictícias
backend/migracoes/  Alembic: esquema e base de conhecimento inicial
frontend/src/
  pages/          Simulador, Atendimento, Leads, Base de conhecimento
  components/     celular do simulador, etiquetas
  lib/            cliente da API, tempo real, formatação
docs/prints/      prints do README (gerados com Playwright: gerar-prints.mjs)
```

## Próximos passos (fora desta demonstração)

- `MensageiroCloudApi` + webhook da API oficial do WhatsApp (Meta)
- Login dos atendentes e permissões
- Envio do lead para um CRM (RD Station, Pipedrive) por webhook
