from alembic import context
from sqlalchemy import create_engine

from app import models  # noqa: F401  (registra as tabelas no metadata)
from app.config import obter_configuracoes
from app.db import Base

alvo = Base.metadata


def rodar() -> None:
    url = context.config.attributes.get("url") or obter_configuracoes().database_url
    engine = create_engine(url)
    with engine.connect() as conexao:
        context.configure(connection=conexao, target_metadata=alvo)
        with context.begin_transaction():
            context.run_migrations()


rodar()
