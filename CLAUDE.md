# Atendente de WhatsApp com IA (demonstração de portfólio)

## Stack
- Backend: Python 3.13, FastAPI, SQLAlchemy 2, Alembic, Pydantic, httpx, uv. Pacotes: dominio, ia, whatsapp, servicos, rotas
- Frontend: Vite + React 18 + TypeScript, React Router, TanStack Query, Tailwind CSS 4
- Banco: PostgreSQL 16 via Docker Compose

## Regras
- Integrações externas ficam atrás de interfaces: `ProvedorIA` (Groq ou simulado) e `MensageiroWhatsApp` (simulado)
- Groq é opcional: sem `GROQ_API_KEY` a IA simulada responde; com chave, falhas da Groq caem no simulado
- Código e mensagens em português; dados fictícios ("Aurora Móveis Planejados"); sempre apresentado como demonstração
- Toda mudança de estado da conversa passa por `validar_transicao` e grava `EventoConversa`
- Eventos de tempo real só são publicados depois do commit (`Atendimento._confirmar`)
- Testar antes de seguir: `cd backend && uv run ruff check . && uv run pytest` e `cd frontend && npm run build`

## Base de conhecimento
- Perguntas frequentes (`faq`) + documentos (`documento` → `trecho` com `tsvector` português, índice GIN). Busca em `servicos/conhecimento.py`
- Memória (`memoria_resposta`, `pg_trgm`): 👍 ou correção viram memória; consultada antes da IA; vence quando a FAQ/documento de origem muda (`memoria.invalidar_por_fonte`)
- 👎 sem correção e "IA não sabe" viram `pergunta_pendente`
- `ProvedorRoteado`: modelo pequeno no simples, grande no difícil, reserva entre eles e no simulado. Prova em `servicos/prova.py`

## Estados da conversa
BOT → FILA (cliente pede humano ou IA não sabe 2x seguidas) → HUMANO (atendente assume) → BOT (devolve) · qualquer ativo → ENCERRADA → BOT (cliente volta). Na FILA o bot só avisa a posição a cada 5 min. Fora do horário (seg–sex 9–18h, sáb 9–13h) avisa quando o time volta.

IDs de opção: `int_{interesse}`, `humano`, `menu`, `sair_fila`.

## Testes
Usam Postgres (`atendente_teste`), relógio falso (`RelogioFalso`) e IA simulada. O provedor Groq é testado com `httpx.MockTransport`.

## Fora do escopo
Webhook real do WhatsApp, login de atendentes, integração com CRM.
