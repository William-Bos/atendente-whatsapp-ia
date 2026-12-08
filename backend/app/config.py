"""Configurações lidas de variáveis de ambiente (ou do arquivo .env)."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracoes(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://atendente:atendente@localhost:5432/atendente"

    # Provedor de IA: "groq" usa a API da Groq (modelos open source como o Llama);
    # "simulado" usa regras locais e funciona sem chave nenhuma.
    ia_provedor: str = "auto"
    groq_api_key: str | None = None
    groq_modelo: str = "llama-3.3-70b-versatile"
    groq_url: str = "https://api.groq.com/openai/v1/chat/completions"
    groq_timeout_segundos: float = 15.0

    nome_loja: str = "Aurora Móveis Planejados"
    fuso_horario: str = "America/Sao_Paulo"
    # Depois de quantas respostas seguidas sem saber, a IA passa para a fila sozinha
    limite_tentativas_sem_resposta: int = 2
    atendentes: list[str] = ["Ana", "Bruno", "Carla"]
    cors_origens: list[str] = ["http://localhost:5173"]

    @property
    def provedor_efetivo(self) -> str:
        if self.ia_provedor == "auto":
            return "groq" if self.groq_api_key else "simulado"
        return self.ia_provedor


@lru_cache
def obter_configuracoes() -> Configuracoes:
    return Configuracoes()
