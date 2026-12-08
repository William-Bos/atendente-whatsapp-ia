"""Esquema inicial: base de conhecimento, leads, conversas, mensagens e eventos.

Revision ID: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "faq",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("pergunta", sa.String(200), nullable=False),
        sa.Column("resposta", sa.Text, nullable=False),
        sa.Column("palavras_chave", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("ativo", sa.Boolean, nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "lead",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("telefone", sa.String(20), nullable=False, unique=True),
        sa.Column("nome", sa.String(120)),
        sa.Column("interesse", sa.String(40)),
        sa.Column("status", sa.String(20), nullable=False, server_default="NOVO"),
        sa.Column("observacao", sa.Text),
        sa.Column("criado_em", TZ, nullable=False, server_default=sa.func.now()),
        sa.Column("atualizado_em", TZ, nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "conversa",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("telefone", sa.String(20), nullable=False, unique=True),
        sa.Column("lead_id", sa.Integer, sa.ForeignKey("lead.id"), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="BOT"),
        sa.Column("atendente", sa.String(60)),
        sa.Column("motivo_fila", sa.String(40)),
        sa.Column("entrou_fila_em", TZ),
        sa.Column("tentativas_sem_resposta", sa.Integer, nullable=False, server_default="0"),
        sa.Column("nao_lidas", sa.Integer, nullable=False, server_default="0"),
        sa.Column("ultima_mensagem_em", TZ),
        sa.Column("criado_em", TZ, nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("estado IN ('BOT', 'FILA', 'HUMANO', 'ENCERRADA')", name="ck_conversa_estado"),
        sa.CheckConstraint("estado <> 'HUMANO' OR atendente IS NOT NULL", name="ck_conversa_humano_tem_atendente"),
    )
    # A fila é sempre lida por ordem de chegada
    op.create_index("ix_conversa_fila", "conversa", ["entrou_fila_em"], postgresql_where=sa.text("estado = 'FILA'"))
    op.create_table(
        "mensagem",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("conversa_id", sa.Integer, sa.ForeignKey("conversa.id", ondelete="CASCADE"), nullable=False),
        sa.Column("autor", sa.String(20), nullable=False),
        sa.Column("nome_autor", sa.String(60)),
        sa.Column("tipo", sa.String(20), nullable=False, server_default="texto"),
        sa.Column("texto", sa.Text, nullable=False),
        sa.Column("opcoes", sa.JSON),
        sa.Column("origem_resposta", sa.String(20)),
        sa.Column("criado_em", TZ, nullable=False),
    )
    op.create_index("ix_mensagem_conversa_id", "mensagem", ["conversa_id"])
    op.create_table(
        "evento_conversa",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("conversa_id", sa.Integer, sa.ForeignKey("conversa.id", ondelete="CASCADE"), nullable=False),
        sa.Column("de", sa.String(20), nullable=False),
        sa.Column("para", sa.String(20), nullable=False),
        sa.Column("motivo", sa.String(40), nullable=False),
        sa.Column("atendente", sa.String(60)),
        sa.Column("criado_em", TZ, nullable=False),
    )
    op.create_index("ix_evento_conversa_conversa_id", "evento_conversa", ["conversa_id"])


def downgrade() -> None:
    for tabela in ("evento_conversa", "mensagem", "conversa", "lead", "faq"):
        op.drop_table(tabela)
