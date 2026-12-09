# Demo online: Supabase + Vercel (plano grátis)

O banco fica no **Supabase**. O backend (FastAPI) e o frontend (React) ficam em **dois projetos da Vercel**, e o frontend repassa `/api/*` para o backend.

Cada demo do portfólio usa um **schema próprio** dentro de um único projeto do Supabase (`atendente`, `agendamento`, ...). Isso é necessário porque o plano grátis do Supabase permite só 2 projetos ativos. O app escolhe o schema pela variável `DATABASE_SCHEMA`.

Na Vercel o backend roda como função serverless, e o WebSocket não serve para avisar todas as instâncias. Por isso, quando o painel está num endereço `*.vercel.app`, ele consulta a API a cada 2 segundos em vez de usar o WebSocket. Rodando local ou no Docker, continua tudo em tempo real.

## 1. Supabase (uma vez, serve para todas as demos)

1. Crie uma conta em https://supabase.com e um projeto, por exemplo `portfolio-demos`, na região São Paulo. Guarde a senha do banco.
2. Em **Database → Extensions**, ative a extensão `pg_trgm`. Ela é usada pela memória de respostas aprovadas.
3. Em **Connect** (botão no topo), copie a connection string do **Session pooler**. Ela tem este formato:
   `postgresql://postgres.<ref>:<senha>@aws-0-sa-east-1.pooler.supabase.com:5432/postgres`
4. Troque o começo `postgresql://` por `postgresql+psycopg://`. Essa é a `DATABASE_URL` usada nos passos abaixo.

## 2. Criar as tabelas e os dados de exemplo (pelo GitHub)

No repositório, abra **Settings → Secrets and variables → Actions** e cadastre:

- o secret `DATABASE_URL_ONLINE`, com a `DATABASE_URL` do passo 1;
- a variável `DATABASE_SCHEMA`, com o valor `atendente`.

Depois, em **Actions → Demo online → Run workflow**, rode o workflow uma vez. Ele cria o schema e as tabelas e gera uma semana de conversas de exemplo.

O mesmo workflow roda sozinho a cada 3 dias. Ele gera as conversas de exemplo de novo, para os gráficos dos "últimos 7 dias" não ficarem vazios. Isso também movimenta o banco, então o Supabase grátis não pausa o projeto por falta de uso.

## 3. Vercel: backend

1. Crie uma conta em https://vercel.com, entrando com o GitHub.
2. Clique em **Add New → Project**, importe o repositório e configure:
   - **Project Name:** `atendente-whatsapp-ia`
   - **Root Directory:** `backend`
   - **Environment Variables:**
     - `DATABASE_URL`: a mesma URL do passo 1
     - `DATABASE_SCHEMA`: `atendente`
     - `GROQ_API_KEY` (opcional): sem ela, a IA simulada responde
3. Clique em **Deploy**. A Vercel acha o `app` do FastAPI pelo `[tool.vercel]` do `pyproject.toml`.
4. Teste o endereço `https://atendente-whatsapp-ia.vercel.app/api/saude`. Ele deve responder `{"status":"ok"}`.

## 4. Vercel: frontend

1. Clique em **Add New → Project** e importe o mesmo repositório:
   - **Project Name:** `atendente-whatsapp-ia-front`
   - **Root Directory:** `frontend`. A Vercel detecta o Vite sozinha.
2. Se o backend ficou com outro endereço, troque a URL em `frontend/vercel.json` antes do deploy.
3. Clique em **Deploy** e abra o endereço `https://atendente-whatsapp-ia-front.vercel.app`.

## Observações

- O painel pede login. A equipe é criada pelo modelo do negócio com a senha `SENHA_INICIAL` (padrão `painel123`; para mudar, crie o secret `SENHA_INICIAL` no GitHub e a variável `SENHA_INICIAL` na Vercel do backend).
- Para trocar o negócio (ex.: deixar a clínica), rode o workflow **Demo online** em *Actions → Run workflow* com `modelo = clinica`. Isso apaga tudo e recria equipe, filas, base de conhecimento e exemplos. O workflow agendado a cada 3 dias recria só as conversas de exemplo, mantendo o negócio.
- A chave da Groq fica só nas variáveis da Vercel e nunca vai para o frontend.
- Para outra demo do portfólio, use o mesmo projeto do Supabase com outro `DATABASE_SCHEMA`.
