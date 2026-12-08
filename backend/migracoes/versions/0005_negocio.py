"""Perfil do negócio configurável (nome, horário, atendentes, interesses, tom de voz).

Começa com o modelo de móveis planejados, que era o que estava fixo no código.

Revision ID: 0005
"""

import sqlalchemy as sa
from alembic import op

from app.dominio.modelos_negocio import MODELOS

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    negocio = op.create_table(
        "negocio",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("modelo", sa.String(30), nullable=False),
        sa.Column("dados", sa.JSON, nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.bulk_insert(negocio, [{"id": 1, "modelo": "moveis", "dados": MODELOS["moveis"].perfil}])


def downgrade() -> None:
    op.drop_table("negocio")
