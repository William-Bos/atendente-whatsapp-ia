"""Perguntas frequentes da loja fictícia Aurora Móveis Planejados.

Revision ID: 0002
"""

import sqlalchemy as sa
from alembic import op

from app.dominio.modelos_negocio import FAQS_MOVEIS

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

FAQS = FAQS_MOVEIS


def upgrade() -> None:
    faq = sa.table(
        "faq",
        sa.column("pergunta", sa.String),
        sa.column("resposta", sa.Text),
        sa.column("palavras_chave", sa.JSON),
        sa.column("ativo", sa.Boolean),
    )
    op.bulk_insert(faq, [
        {"pergunta": p, "resposta": r, "palavras_chave": chaves, "ativo": True} for p, r, chaves in FAQS
    ])


def downgrade() -> None:
    op.execute("DELETE FROM faq")
