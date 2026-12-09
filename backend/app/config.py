"""Configurações lidas de variáveis de ambiente (ou do arquivo .env)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracoes(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://atendente:atendente@localhost:5432/atendente"
    # Schema próprio no banco: várias demos dividem um único Postgres (ex.: um projeto do Supabase)
    database_schema: str | None = None
    # A Vercel define VERCEL=1: sem pool de conexões, porque cada função pode ser encerrada a qualquer momento
    vercel: bool = False

    # Provedor de IA: "groq" usa a API da Groq (modelos open source como o Llama);
    # "simulado" usa regras locais e funciona sem chave nenhuma.
    ia_provedor: str = "auto"
    groq_api_key: str | None = None
    # Roteamento: pergunta simples vai para o modelo pequeno (mais barato e rápido),
    # pergunta difícil vai para o grande. Se um falhar, o outro assume; depois, o simulado.
    groq_modelo: str = "llama-3.3-70b-versatile"  # modelo grande (perguntas difíceis)
    groq_modelo_simples: str = "llama-3.1-8b-instant"  # modelo pequeno (perguntas simples)
    # Modelos comparados na prova de qualidade (qualquer modelo de texto da Groq serve)
    groq_modelos_prova: list[str] = [
        "llama-3.1-8b-instant",
        "llama-3.3-70b-versatile",
        "openai/gpt-oss-20b",
        "openai/gpt-oss-120b",
    ]
    groq_url: str = "https://api.groq.com/openai/v1/chat/completions"
    groq_timeout_segundos: float = 15.0

    # Nome, horário, atendentes e interesses ficam na tabela `negocio` (tela de Configurações)
    fuso_horario: str = "America/Sao_Paulo"
    # Depois de quantas respostas seguidas sem saber, a IA passa para a fila sozinha
    limite_tentativas_sem_resposta: int = 2
    cors_origens: list[str] = ["http://localhost:5173"]
    # Senha de quem entra pela primeira vez (equipe criada pelo modelo ou pelo gestor sem senha definida)
    senha_inicial: str = "painel123"
    # Quanto tempo o login dura sem precisar entrar de novo
    sessao_horas: int = 12

    @property
    def provedor_efetivo(self) -> str:
        if self.ia_provedor == "auto":
            return "groq" if self.groq_api_key else "simulado"
        return self.ia_provedor


@lru_cache
def obter_configuracoes() -> Configuracoes:
    return Configuracoes()
