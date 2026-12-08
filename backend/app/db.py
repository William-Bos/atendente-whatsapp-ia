import re
from collections.abc import Iterator

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import Configuracoes, obter_configuracoes

NOME_SCHEMA = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")


class Base(DeclarativeBase):
    pass


def criar_engine(cfg: Configuracoes, url: str | None = None) -> Engine:
    """Engine do app e das migrações.

    - Com `DATABASE_SCHEMA`, toda conexão usa `search_path = <schema>, extensions, public`:
      as tabelas desta demo ficam no schema dela e as extensões (pg_trgm) continuam visíveis.
    - Na Vercel, sem pool (cada requisição abre e fecha a conexão, de preferência pelo pooler do Supabase).
    - `prepare_threshold=None` desliga prepared statements, que poolers em modo transação não aceitam.
    """
    opcoes: dict = {"pool_pre_ping": True, "connect_args": {"prepare_threshold": None}}
    if cfg.vercel:
        opcoes["poolclass"] = NullPool
    engine = create_engine(url or cfg.database_url, **opcoes)

    schema = cfg.database_schema
    if schema:
        if not NOME_SCHEMA.match(schema):
            raise ValueError(f"DATABASE_SCHEMA inválido: {schema!r}")

        @event.listens_for(engine, "connect")
        def usar_schema(conexao_dbapi, _registro):
            with conexao_dbapi.cursor() as cursor:
                cursor.execute(f"SET search_path TO {schema}, extensions, public")
            conexao_dbapi.commit()

    return engine


engine = criar_engine(obter_configuracoes())
SessaoLocal = sessionmaker(bind=engine, expire_on_commit=False)


def obter_sessao() -> Iterator[Session]:
    with SessaoLocal() as sessao:
        yield sessao
