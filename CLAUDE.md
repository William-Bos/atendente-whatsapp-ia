# Central de atendimento no WhatsApp com IA (clínica)

## Stack
- Backend: Python 3.13, FastAPI, SQLAlchemy 2, Alembic, Pydantic, httpx, uv. Pacotes: dominio, ia, whatsapp, servicos, rotas
- Frontend: Vite + React 18 + TypeScript, React Router, TanStack Query, Tailwind CSS 4
- Banco: PostgreSQL 16 via Docker Compose

## Regras
- Integrações externas ficam atrás de interfaces: `ProvedorIA` (Groq ou simulado) e `MensageiroWhatsApp` (simulado)
- Groq é opcional: sem `GROQ_API_KEY` a IA simulada responde; com chave, falhas da Groq caem no simulado
- Código e mensagens em português; empresas fictícias. Sem selos de "demonstração" nas telas (o dono pediu); o README diz que os dados são fictícios e o WhatsApp é simulado
- Nada do nicho no código: nome, horário, atendentes, interesses e tom de voz vêm de `servicos/negocio.carregar` (tabela `negocio`). Modelos prontos (clínica = padrão, móveis, imobiliária) em `dominio/modelos_negocio.py`, cada um com filas, equipe, etiquetas, respostas rápidas e orientações
- Toda mudança de estado da conversa passa por `validar_transicao` e grava `EventoConversa`
- Eventos de tempo real só são publicados depois do commit (`Atendimento._confirmar`)
- Testar antes de seguir: `cd backend && uv run ruff check . && uv run pytest` e `cd frontend && npm run build`

## Base de conhecimento
- Perguntas frequentes (`faq`) + documentos (`documento` → `trecho` com `tsvector` português, índice GIN). Busca em `servicos/conhecimento.py`
- Memória (`memoria_resposta`, `pg_trgm`): 👍 ou correção viram memória; consultada antes da IA; vence quando a FAQ/documento de origem muda (`memoria.invalidar_por_fonte`)
- 👎 sem correção e "IA não sabe" viram `pergunta_pendente`
- `ProvedorRoteado`: modelo pequeno no simples, grande no difícil, reserva entre eles e no simulado. Prova em `servicos/prova.py`

## Equipe e filas
- Login: `Authorization: Bearer` (scrypt + token SHA-256, 12 h). Senha da equipe criada por modelo: `SENHA_INICIAL` (padrão painel123). Gestão (`GESTOR`) configura; atendente atende
- Distribuição em `Atendimento._distribuir`: `pg_advisory_xact_lock`, só ONLINE + membro da fila + abaixo do limite; menor carga, depois quem recebeu há mais tempo
- Transferir para fila volta para FILA; para pessoa atribui direto. Notas internas são mensagens `NOTA` (o simulador nunca recebe)
- Apresentação automática de quem assume tem `origem_resposta="apresentacao"` (copiloto e sugestões ignoram)

## IA (padrão dos produtos grandes)
- Orientações (`servicos/orientacoes.py`): instruções vão no prompt; com gatilhos + fila encaminham antes da memória e da IA. Nascem rascunho (`ativa=False`); `/api/treinamento/testar` com `incluirRascunhos`
- Agenda (`servicos/agenda.py`): `agendamento_online` no perfil; slots de 1 h no expediente, ≥2 h de antecedência, até 14 dias; índice único parcial evita dupla marcação
- Copiloto (`servicos/copiloto.py`): resumo (Groq `resumir`, senão regras) e rascunho; sugestão de conteúdo = primeira resposta da equipe depois de uma pendência
- Desempenho: `servicos/desempenho_ia.py` (`/api/ia/desempenho`)

## Estados da conversa
BOT → FILA (paciente pede humano, IA não sabe 2x ou orientação encaminha) → HUMANO (distribuída ou assumida) → BOT (devolve); FILA→FILA e HUMANO→FILA/HUMANO são transferências · qualquer ativo → ENCERRADA → BOT (cliente volta). Na FILA o bot só avisa a posição a cada 5 min. Fora do horário configurado avisa quando o time volta.

IDs de opção: `int_{interesse}`, `humano`, `menu`, `sair_fila`, `agendar`, `agenda_{epoch}`.

## Testes
Usam Postgres (`atendente_teste`), relógio falso (`RelogioFalso`) e IA simulada. Teste que troca o negócio é desfeito no `conftest` (volta ao modelo de móveis, logado como rodrigo@auroramoveis.com.br); testes da clínica usam a fixture `clinica` (helena@sorrisopleno.com.br). O provedor Groq é testado com `httpx.MockTransport`.

## Rodar
Só local (William não usa mais a Vercel). `docker compose up --build`: o backend roda `alembic upgrade head`, `python -m app.iniciar` (clínica + exemplos se o banco não tem conversas) e a API; frontend em :8080 com nginx repassando /api e /api/ws. `python -m app.popular_demo [--modelo clinica]` recria os exemplos.

## Fora do escopo
Webhook real do WhatsApp, integração com CRM.

- README.md é vitrine para contratante: o que resolve, link da demo, prints, funcionalidades, tecnologias em uma linha e aviso de demonstração com empresa fictícia. Nada de variáveis de ambiente, comandos, caminhos de arquivo ou deploy no README: isso vai em `docs/TECNICO.md`.
