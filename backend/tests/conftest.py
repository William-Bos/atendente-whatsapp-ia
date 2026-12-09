import os
from datetime import UTC, datetime, timedelta

os.environ.setdefault(
    "DATABASE_URL", "postgresql+psycopg://atendente:atendente@localhost:5432/atendente_teste"
)
os.environ["IA_PROVEDOR"] = "simulado"

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.db import SessaoLocal, engine  # noqa: E402
from app.dependencias import obter_ia, obter_relogio  # noqa: E402
from app.dominio.modelos_negocio import MODELOS  # noqa: E402
from app.ia.simulado import ProvedorSimulado  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Negocio  # noqa: E402
from app.servicos import negocio, operacao  # noqa: E402

# Segunda-feira, 7/12/2026, 14h em São Paulo: loja aberta
SEGUNDA_14H = datetime(2026, 12, 7, 17, 0, tzinfo=UTC)


class RelogioFalso:
    def __init__(self, agora: datetime = SEGUNDA_14H):
        self.agora = agora

    def __call__(self) -> datetime:
        return self.agora

    def avancar(self, **delta) -> None:
        self.agora += timedelta(**delta)


@pytest.fixture(scope="session", autouse=True)
def banco():
    with engine.begin() as conexao:
        conexao.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    yield


@pytest.fixture(autouse=True)
def limpar_dados():
    yield
    with engine.begin() as conexao:
        conexao.execute(text(
            "TRUNCATE evento_conversa, mensagem, conversa_etiqueta, agendamento, conversa, lead, pergunta_pendente,"
            " memoria_resposta, rodada_prova RESTART IDENTITY CASCADE"
        ))
        # mantém só o manual criado pela migração
        conexao.execute(text("DELETE FROM documento WHERE id > (SELECT min(id) FROM documento)"))
    # Teste que trocou o negócio (modelo ou configurações) volta para o de móveis
    with SessaoLocal() as sessao:
        linha = sessao.get(Negocio, 1)
        if linha.modelo != "moveis" or linha.dados != MODELOS["moveis"].perfil:
            negocio.aplicar_modelo(sessao, "moveis")
        else:  # equipe, filas e etiquetas voltam ao que o modelo cria
            sessao.execute(text("TRUNCATE sessao_login, atendente_fila, atendente, fila, etiqueta, resposta_rapida,"
                                " orientacao RESTART IDENTITY CASCADE"))
            sessao.expunge_all()
            operacao.semear_operacao(sessao, MODELOS["moveis"])
        sessao.commit()


@pytest.fixture
def relogio() -> RelogioFalso:
    return RelogioFalso()


SENHA = "painel123"


def entrar(http: TestClient, email: str, senha: str = SENHA) -> dict:
    r = http.post("/api/auth/entrar", json={"email": email, "senha": senha})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


class Painel:
    """O painel aberto por uma pessoa da equipe: painel.post(...) já vai com o login dela."""

    def __init__(self, http: TestClient, email: str):
        self.http, self.cabecalho = http, entrar(http, email)
        self.eu = http.get("/api/auth/eu", headers=self.cabecalho).json()

    def get(self, url, **kw):
        return self.http.get(url, headers=self.cabecalho, **kw)

    def post(self, url, **kw):
        return self.http.post(url, headers=self.cabecalho, **kw)

    def put(self, url, **kw):
        return self.http.put(url, headers=self.cabecalho, **kw)

    def delete(self, url, **kw):
        return self.http.delete(url, headers=self.cabecalho, **kw)

    def status(self, status: str) -> dict:
        r = self.put("/api/auth/eu/status", json={"status": status})
        assert r.status_code == 200, r.text
        return r.json()


@pytest.fixture
def cliente(relogio):
    """Cliente HTTP já logado como gestor (as rotas do painel exigem login)."""
    app.dependency_overrides[obter_relogio] = lambda: relogio
    app.dependency_overrides[obter_ia] = ProvedorSimulado
    with TestClient(app) as c:
        c.headers.update(entrar(c, "rodrigo@auroramoveis.com.br"))
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def painel(cliente):
    """painel("ana") abre o painel logado como a Ana."""
    abertos: dict[str, Painel] = {}

    def abrir(usuario: str, dominio: str = "auroramoveis.com.br") -> Painel:
        if usuario not in abertos:
            abertos[usuario] = Painel(cliente, f"{usuario}@{dominio}")
        return abertos[usuario]

    return abrir


class Cliente:
    """Atalho para escrever os testes como uma conversa: zap.diz('oi')."""

    def __init__(self, http: TestClient, telefone: str, nome: str | None = None):
        self.http, self.telefone, self.nome = http, telefone, nome

    def diz(self, texto: str) -> list[dict]:
        r = self.http.post("/api/simulador/mensagens", json={"telefone": self.telefone, "nome": self.nome,
                                                              "texto": texto})
        assert r.status_code == 200, r.text
        return r.json()

    def toca(self, opcao_id: str) -> list[dict]:
        r = self.http.post("/api/simulador/mensagens", json={"telefone": self.telefone, "opcaoId": opcao_id})
        assert r.status_code == 200, r.text
        return r.json()

    def conversa(self) -> dict:
        return self.http.get(f"/api/simulador/conversas/{self.telefone}").json()


@pytest.fixture
def maria(cliente) -> Cliente:
    return Cliente(cliente, "5511988880001", "Maria Souza")


@pytest.fixture
def joao(cliente) -> Cliente:
    return Cliente(cliente, "5511988880002", "João")
