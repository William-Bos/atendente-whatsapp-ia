from alembic import context
from sqlalchemy import text

from app import models  # noqa: F401  (registra as tabelas no metadata)
from app.config import obter_configuracoes
from app.db import Base, criar_engine

alvo = Base.metadata


def rodar() -> None:
    cfg = obter_configuracoes()
    engine = criar_engine(cfg, context.config.attributes.get("url"))
    if cfg.database_schema:  # nome já validado em criar_engine
        with engine.begin() as conexao:
            conexao.execute(text(f"CREATE SCHEMA IF NOT EXISTS {cfg.database_schema}"))
    with engine.connect() as conexao:
        context.configure(connection=conexao, target_metadata=alvo)
        with context.begin_transaction():
            context.run_migrations()


rodar()
