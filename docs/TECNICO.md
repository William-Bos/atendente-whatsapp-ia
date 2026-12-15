<!-- Parte técnica (antigo README). O README.md da raiz é a vitrine para clientes. -->

# Central de atendimento no WhatsApp com IA para clínicas

Painel de atendimento para a recepção de uma clínica odontológica: uma assistente virtual responde os pacientes no WhatsApp 24 horas e, quando precisa de gente, a conversa entra na **fila do setor certo** e vai sozinha para quem está disponível. A equipe atende, transfere entre filas e pessoas, usa etiquetas, notas internas e respostas rápidas, e a gestão acompanha tudo em tempo real.

A IA segue o modelo dos produtos grandes de atendimento (Intercom Fin, Zendesk AI): responde só com o que está na **base de conhecimento**, obedece às **orientações da equipe**, **marca a avaliação** sozinha na agenda, é **testada antes de publicar** e tem um **ciclo de melhoria** (desempenho, sugestões de conteúdo a partir das respostas da equipe e copiloto para quem atende). Os modelos são open source (Llama) pela API da Groq; sem chave, uma IA por regras responde e tudo continua funcionando.

A clínica (*Sorriso Pleno Odontologia*), a equipe e os pacientes são fictícios. O WhatsApp é simulado nesta versão: as mensagens não saem pelo WhatsApp real.

**Para rodar:** `docker compose up --build` e abra http://localhost:8080 (detalhes em [Como rodar](#como-rodar)). Entre com `fernanda@sorrisopleno.com.br` (recepção) ou `helena@sorrisopleno.com.br` (gestora), senha `painel123`. Use *Testar no celular* para ser o paciente.

![Início da recepcionista: filas agora, equipe e suas conversas](prints/01-inicio.png)

## O que resolve

| Problema real da recepção | Como o sistema resolve |
| --- | --- |
| Todo mundo responde todo mundo no mesmo celular | Login por pessoa; cada conversa tem dono, e só ele responde |
| Paciente de implante caindo com quem só marca limpeza | **Filas por setor** (Recepção, Orçamentos, Urgência, Pós-tratamento); o que o paciente procura escolhe a fila |
| Uma recepcionista afogada e outra parada | **Distribuição automática**: vai para quem está disponível, faz parte da fila e tem vaga (limite de conversas), com menos conversas e há mais tempo sem receber |
| Passar o paciente e ele ter que explicar tudo de novo | **Transferir** para outra fila ou direto para uma pessoa, com nota; o copiloto preenche a nota com o **resumo da conversa** |
| Combinados internos que o paciente não pode ver | **Notas internas** na conversa e **etiquetas** (convênio, orçamento enviado, primeira consulta) com filtro |
| Paciente com dor esperando na fila geral | **Orientação** com palavras-gatilho: "muita dor", "inchado" vão direto para a Urgência, sem passar pela IA |
| IA que dá diagnóstico ou inventa preço | Orientações da equipe (nunca diagnosticar, preço só depois da avaliação) vão em toda resposta; a IA só usa a base e cita a fonte |
| Recepção ocupada marcando horário | A IA **mostra os horários livres e marca a avaliação** sozinha; nunca marca o mesmo horário duas vezes |
| Mudar a IA sem saber se vai quebrar | Toda orientação nasce **rascunho** e é testada em "Testar a IA" antes de publicar |
| Não saber o que a IA resolve | **Desempenho da IA**: % resolvido sozinho, por que passou para a equipe, conteúdo mais usado, acerto nas avaliações |
| A mesma pergunta sem resposta toda semana | A resposta que a equipe deu ao paciente vira **sugestão de conteúdo**; um clique ensina a IA |
| Responder rápido sem errar | **Copiloto**: rascunho da resposta com a fonte (a pessoa revisa e envia) e respostas rápidas com "/" |

## Telas

| Entrar | Conversa com resumo do copiloto |
| --- | --- |
| ![Login](prints/00-login.png) | ![Conversa](prints/02-conversa.png) |

| Copiloto: rascunho com a fonte | Transferir com o resumo como nota |
| --- | --- |
| ![Copiloto](prints/03-copiloto.png) | ![Transferir](prints/04-transferir.png) |

| Paciente marca a avaliação pelo WhatsApp | Equipe e filas |
| --- | --- |
| ![Agenda pelo WhatsApp](prints/05-agenda-pelo-whatsapp.png) | ![Equipe e filas](prints/06-equipe-filas.png) |

| Agenda | Desempenho da IA |
| --- | --- |
| ![Agenda](prints/07-agenda.png) | ![Desempenho da IA](prints/08-desempenho-ia.png) |

| Nova orientação (encaminha para a fila) | Orientações publicadas e rascunhos |
| --- | --- |
| ![Nova orientação](prints/09-nova-orientacao.png) | ![Orientações](prints/10-orientacoes.png) |

| Testar o rascunho antes de publicar | Sugestões de conteúdo vindas da equipe |
| --- | --- |
| ![Testar](prints/11-testar-rascunho.png) | ![Sugestões](prints/12-sugestoes.png) |

## A lógica

### Filas e distribuição automática

```
paciente pede atendimento ──▶ fila do que ele procura (implante → Orçamentos; resto → fila padrão)
                               │
                               ▼
              pg_advisory_xact_lock (uma distribuição por vez)
                               │
     candidatos = ONLINE, membros da fila, conversas < limite
                               │
     escolhe: menos conversas → recebeu há mais tempo → fila anda por ordem de chegada
```

- Quem entra em **pausa** ou sai não recebe; quando alguém fica disponível ou libera vaga, a fila anda na hora.
- **Pegar a próxima** usa `SELECT ... FOR UPDATE SKIP LOCKED`: duas pessoas clicando juntas nunca pegam o mesmo paciente.
- **Transferir para fila** devolve a conversa para a espera (com a espera original contando nas métricas); **para pessoa** atribui direto, mesmo acima do limite, porque é uma decisão humana.
- Toda passagem grava um evento (`DISTRIBUIDA`, `TRANSFERIDA_FILA`, `TRANSFERIDA_ATENDENTE`, `ENCAMINHADA_PELA_IA`) com a nota, que aparece no "Caminho da conversa".
- Atendente vê as filas dele; só a gestão configura filas, equipe, etiquetas e orientações.

### A IA como nos produtos grandes

| Peça | Como funciona aqui |
| --- | --- |
| **Fontes** | Perguntas frequentes + documentos, buscados com full-text em português (RAG). A IA cita a fonte e não responde o que a base não cobre |
| **Orientações** | Regras da equipe que vão no prompt de toda resposta. Com palavras-gatilho e fila, encaminham de forma determinística antes da memória e da IA |
| **Ações** | Com a agenda ligada, a intenção `agendar` mostra os horários livres (lista do WhatsApp) e marca. Índice único parcial no Postgres (`inicio WHERE status = 'AGENDADO'`) + savepoint impedem dois pacientes no mesmo horário |
| **Testar antes de publicar** | Orientação nova é rascunho; "Testar a IA" com "incluir rascunhos" mostra o que aconteceria, sem afetar pacientes |
| **Ciclo de melhoria** | Desempenho (resolução, motivos de passagem, conteúdo usado, 👍/👎), pendências do que a IA não soube e **sugestão** com a resposta que a equipe deu |
| **Copiloto** | Resumo da conversa (Groq; sem Groq, montado pelos dados da conversa) e rascunho de resposta com a fonte. Nada é enviado sem a pessoa revisar |

### Máquina de estados da conversa

```mermaid
stateDiagram-v2
    [*] --> BOT
    BOT --> FILA: paciente pede atendimento,<br/>IA não sabe 2x ou orientação encaminha
    FILA --> FILA: transferida para outra fila
    FILA --> BOT: paciente sai da fila
    FILA --> HUMANO: distribuída ou assumida
    BOT --> HUMANO: atendente assume
    HUMANO --> FILA: transferida para outra fila
    HUMANO --> HUMANO: transferida para outra pessoa
    HUMANO --> BOT: atendente devolve para a IA
    BOT --> ENCERRADA: encerrar
    FILA --> ENCERRADA: encerrar
    HUMANO --> ENCERRADA: encerrar
    ENCERRADA --> BOT: cliente volta a escrever
```

Cada mudança passa por `validar_transicao` ([`dominio/estados.py`](../backend/app/dominio/estados.py)), que confere a dupla *estado de origem → destino* **e o motivo**. Nenhum caminho do código consegue, por exemplo, devolver para a IA uma conversa que ninguém assumiu. Toda transição vira um registro em `evento_conversa`, que é a base das métricas de fila.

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

1. Cada documento é dividido em **trechos por assunto** (parágrafos, ~600 caracteres) em [`servicos/conhecimento.py`](../backend/app/servicos/conhecimento.py).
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

- **Roteamento** ([`ia/fabrica.py`](../backend/app/ia/fabrica.py)): pergunta curta e com resposta clara na base vai para o modelo pequeno (`llama-3.1-8b-instant`), o resto para o grande (`llama-3.3-70b-versatile`). Se um falhar, o outro assume; se os dois caírem, o simulado responde.
- **Prova** ([`servicos/prova.py`](../backend/app/servicos/prova.py)): as respostas aprovadas viram gabarito. Cada modelo da lista `GROQ_MODELOS_PROVA` responde todas, sem memória e sem reserva, e ganha nota pelo quanto cobre os fatos do gabarito (números e palavras importantes). O placar mostra acertos, tempo médio e tokens por resposta.

### IA atrás de uma interface

```
Atendimento ──▶ ProvedorIA (interface)
                  ├── ProvedorGroq        Llama via API da Groq, resposta em JSON validada
                  ├── ProvedorSimulado    regras e palavras-chave, sem chave de API
                  └── ProvedorComReserva  tenta a Groq; se cair, responde com o simulado
```

O JSON do modelo é validado antes de usar: intenção desconhecida ou resposta vazia vira erro (e cai no simulado), e um `faq_id` ou interesse que não existe é descartado. O WhatsApp segue a mesma ideia: o atendimento só conhece a interface `MensageiroWhatsApp`, e a implementação desta versão (`MensageiroSimulado`) grava no banco. Trocar pela API oficial da Meta não mexe nas regras.

## Tecnologias

- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2, Alembic, Pydantic, httpx, pytest, ruff, uv
- **Frontend:** React 18, TypeScript, Vite, TanStack Query, React Router, Tailwind CSS
- **Banco:** PostgreSQL 16
- **Tempo real:** WebSocket (`/api/ws`) com reconexão automática. Se o WebSocket não conectar, o painel consulta a cada 2 s
- **IA:** modelos open source na Groq (Llama 3.1 8B e 3.3 70B no roteamento; GPT-OSS 20B e 120B também na prova, tudo configurável) ou IA simulada
- **Busca:** full-text do PostgreSQL em português (`tsvector` + GIN) e similaridade por trigramas (`pg_trgm`) para a memória
- **Infra:** Docker Compose, GitHub Actions (lint, testes com Postgres e build do frontend)

## Como rodar

### Com Docker (mais simples)

Precisa só do [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
cp .env.example .env          # opcional: coloque sua GROQ_API_KEY para usar a IA real
docker compose up --build
```

Abra **http://localhost:8080** e entre com `helena@sorrisopleno.com.br` (gestora) ou `fernanda@sorrisopleno.com.br`, `lucas@...`, `priscila@...` (equipe), senha `painel123`.

Na primeira vez o backend aplica as migrações e prepara a clínica sozinho: equipe, filas, base de conhecimento, agenda e uma semana de conversas de exemplo. Os dados ficam no volume do Docker; nas próximas vezes ele não mexe em nada. A API fica em http://localhost:8000 e a documentação em http://localhost:8000/docs.

Comandos úteis:

```bash
docker compose exec backend python -m app.popular_demo                    # recria as conversas de exemplo com a data de hoje
docker compose exec backend python -m app.popular_demo --modelo clinica   # volta tudo ao início (apaga o que você mudou)
docker compose down -v                                                    # apaga o banco
```

### Sem Docker (desenvolvimento)

Precisa de Python 3.12+, [uv](https://docs.astral.sh/uv/), Node 22 e um PostgreSQL 16 rodando com usuário, senha e banco `atendente` (ou suba só ele com `docker compose up postgres`).

```bash
# backend
cd backend
uv sync
uv run alembic upgrade head
uv run python -m app.iniciar          # primeira vez: clínica, equipe, filas e exemplos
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
4. Em *Base de conhecimento → Comparar modelos*, rode a prova para comparar os modelos

As mensagens aparecem no painel marcadas como `IA · Groq · <modelo>`, `IA · simulada` ou `Memória`, então dá para ver qual modelo respondeu e quando a reserva entrou.

## Testes

```bash
cd backend
uv run pytest      # precisa do Postgres; usa o banco atendente_teste (veja DATABASE_URL em tests/conftest.py)
uv run ruff check .
```

Os 140 testes cobrem login e permissões, filas, distribuição automática (pausa, limite, fila andando), transferências, etiquetas e notas, orientações (gatilho, rascunho, prompt), agenda (horários livres, conflito, marcar pelo WhatsApp e pelo painel), copiloto, sugestões e desempenho da IA, as configurações e os três modelos prontos (roteiros do simulador e exemplos de cada nicho), a base de conhecimento (divisão em trechos, busca, envio de .txt e .pdf, reindexação), a memória (aprovar, reaproveitar sem chamar a IA, vencer quando a fonte muda, correções e pendências), o roteamento entre modelos, a prova, a máquina de estados, o horário de atendimento, a IA simulada, o provedor da Groq (com HTTP falso: formato da requisição, validação da resposta, fallback), os fluxos completos pela API (fila, posição, assumir, conflito entre atendentes, devolver, encerrar e reabrir), as métricas e o WebSocket.

## API principal

Tudo exige `Authorization: Bearer <token>` (de `POST /api/auth/entrar`), menos o simulador. A documentação completa fica em `/docs`.

| Método | Rota | O que faz |
| --- | --- | --- |
| `POST` | `/api/auth/entrar`, `/api/auth/sair` | Login e logout; `PUT /api/auth/eu/status` (disponível, pausa, offline) |
| `GET` | `/api/conversas?caixa=minhas\|fila\|ia\|todas\|encerradas` | Caixa de entrada com filtros `fila_id`, `etiqueta_id`, `atendente_id`, `busca` |
| `POST` | `/api/conversas/{id}/assumir`, `/api/conversas/proxima/assumir` | Assumir uma conversa ou a próxima das minhas filas |
| `POST` | `/api/conversas/{id}/transferir` | `{filaId}` ou `{atendenteId}`, com `nota` |
| `POST` | `/api/conversas/{id}/mensagens`, `/notas` | Responder o paciente ou nota interna |
| `PUT` | `/api/conversas/{id}/etiquetas` | Etiquetas da conversa |
| `POST` | `/api/conversas/{id}/encerrar`, `/devolver` | Encerrar com motivo ou devolver para a IA |
| `POST` | `/api/conversas/{id}/copiloto/resumo`, `/copiloto/sugestao` | Copiloto |
| `GET/POST/PUT` | `/api/equipe`, `/api/filas`, `/api/etiquetas`, `/api/respostas-rapidas` | Operação (escrita só gestão) |
| `GET/POST/PUT/DELETE` | `/api/orientacoes` | Orientações da IA |
| `GET/POST/PATCH` | `/api/agenda`, `/api/agenda/livres` | Agenda (`409` se o horário foi ocupado) |
| `GET` | `/api/ia/desempenho?dias=7` | Desempenho da IA |
| `POST` | `/api/treinamento/testar` | Pergunta de teste (`incluirRascunhos`) |
| `GET/POST` | `/api/treinamento/pendentes` | Sem resposta, com a sugestão da equipe; `/{id}/ensinar` |
| `GET/POST/PUT/DELETE` | `/api/faqs`, `/api/treinamento/documentos`, `/api/treinamento/memoria` | Base de conhecimento |
| `POST` | `/api/simulador/mensagens` | Mensagem do paciente (no lugar do webhook do WhatsApp) |
| `WS` | `/api/ws?token=` | Eventos: `mensagem`, `conversa`, `equipe`, `agenda` |

## Estrutura

```
backend/app/
  dominio/        estados da conversa, horário, leads, perfil do negócio e modelos prontos
  ia/             interface, provedor Groq, provedor simulado, fallback
  whatsapp/       interface MensageiroWhatsApp + implementação simulada
  servicos/       atendimento (regras e distribuição), operação (equipe e filas), agenda, orientações,
                  copiloto, desempenho da IA, conhecimento (busca), memória, prova e métricas
  rotas/          endpoints FastAPI e WebSocket
  popular_demo.py gera conversas fictícias (--modelo troca o negócio)
  iniciar.py      primeira vez: prepara a clínica
backend/migracoes/  Alembic: esquema, base inicial, equipe e filas (0006), orientações e agenda (0007)
frontend/src/
  pages/          Login, Início, Conversas, Agenda, Contatos, Base de conhecimento, Equipe e filas, Configurações
  components/     celular do simulador, avaliação 👍/👎, abas da base de conhecimento
  lib/            cliente da API, tempo real, formatação
docs/prints/      prints do README (gerados com Playwright: gerar-prints.mjs)
```

## Próximos passos

- `MensageiroCloudApi` + webhook da API oficial do WhatsApp (Meta)
- Lembrete de consulta no dia anterior com confirmação pelo WhatsApp
- Envio do paciente para um CRM ou sistema da clínica por webhook
