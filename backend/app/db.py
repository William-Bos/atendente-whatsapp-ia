from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import obter_configuracoes


class Base(DeclarativeBase):
    pass


engine = create_engine(obter_configuracoes().database_url, pool_pre_ping=True)
SessaoLocal = sessionmaker(bind=engine, expire_on_commit=False)


def obter_sessao() -> Iterator[Session]:
    with SessaoLocal() as sessao:
        yield sessao
