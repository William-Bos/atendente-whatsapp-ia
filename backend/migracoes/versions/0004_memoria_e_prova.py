"""Avaliação certo/errado, memória de respostas aprovadas, modelo que respondeu e prova de qualidade.

Revision ID: 0004
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    # pg_trgm compara textos por trigramas: "qual o prazo de entrega" ~ "qual é o prazo da entrega"
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.add_column("mensagem", sa.Column("referencias", sa.JSON))
    op.add_column("mensagem", sa.Column("modelo", sa.String(60)))
    op.add_column("mensagem", sa.Column("memoria_id", sa.Integer))
    op.add_column("mensagem", sa.Column("avaliacao", sa.String(10)))
    op.add_column("pergunta_pendente", sa.Column("motivo", sa.String(20), nullable=False,
                                                 server_default="SEM_RESPOSTA"))
    op.add_column("pergunta_pendente", sa.Column("resposta_errada", sa.Text))

    op.create_table(
        "memoria_resposta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("pergunta", sa.Text, nullable=False),
        sa.Column("chave", sa.Text, nullable=False),
        sa.Column("resposta", sa.Text, nullable=False),
        sa.Column("fontes", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("faq_id", sa.Integer),
        sa.Column("documento_ids", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("origem", sa.String(20), nullable=False),
        sa.Column("modelo", sa.String(60)),
        sa.Column("aprovada_por", sa.String(60)),
        sa.Column("usos", sa.Integer, nullable=False, server_default="0"),
        sa.Column("ativa", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("motivo_inativa", sa.String(120)),
        sa.Column("criado_em", TZ, nullable=False),
        sa.Column("usada_em", TZ),
    )
    op.execute("CREATE INDEX ix_memoria_chave_trgm ON memoria_resposta USING gin (chave gin_trgm_ops)")

    op.create_table(
        "rodada_prova",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("criado_em", TZ, nullable=False),
        sa.Column("resultado", sa.JSON, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("rodada_prova")
    op.drop_table("memoria_resposta")
    op.drop_column("pergunta_pendente", "resposta_errada")
    op.drop_column("pergunta_pendente", "motivo")
    for coluna in ("avaliacao", "memoria_id", "modelo", "referencias"):
        op.drop_column("mensagem", coluna)
