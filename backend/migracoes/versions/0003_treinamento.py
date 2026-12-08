"""Treinamento da IA: documentos, trechos com busca em português e perguntas pendentes.

Revision ID: 0003
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import TSVECTOR

from app.dominio.modelos_negocio import MANUAL_MOVEIS
from app.ia.texto import normalizar
from app.servicos.conhecimento import dividir_em_trechos

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TITULO = "Manual de produtos e serviços"
MANUAL = MANUAL_MOVEIS


def upgrade() -> None:
    op.add_column("mensagem", sa.Column("fontes", sa.JSON))
    op.create_table(
        "documento",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("titulo", sa.String(150), nullable=False),
        sa.Column("conteudo", sa.Text, nullable=False),
        sa.Column("nome_arquivo", sa.String(200)),
        sa.Column("ativo", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "trecho",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("documento_id", sa.Integer, sa.ForeignKey("documento.id", ondelete="CASCADE"), nullable=False),
        sa.Column("ordem", sa.Integer, nullable=False),
        sa.Column("texto", sa.Text, nullable=False),
        sa.Column("busca", TSVECTOR, nullable=False),
    )
    op.create_index("ix_trecho_documento_id", "trecho", ["documento_id"])
    op.create_index("ix_trecho_busca", "trecho", ["busca"], postgresql_using="gin")
    op.create_table(
        "pergunta_pendente",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("texto", sa.Text, nullable=False),
        sa.Column("telefone", sa.String(20), nullable=False),
        sa.Column("resolvida", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )

    conexao = op.get_bind()
    documento_id = conexao.execute(
        sa.text("INSERT INTO documento (titulo, conteudo) VALUES (:t, :c) RETURNING id"), {"t": TITULO, "c": MANUAL}
    ).scalar_one()
    for ordem, pedaco in enumerate(dividir_em_trechos(MANUAL)):
        conexao.execute(
            sa.text("""
                INSERT INTO trecho (documento_id, ordem, texto, busca) VALUES (
                    :d, :o, :texto,
                    setweight(to_tsvector('portuguese', :titulo_norm), 'A')
                    || setweight(to_tsvector('portuguese', :texto_norm), 'B'))
            """),
            {"d": documento_id, "o": ordem, "texto": pedaco, "titulo_norm": normalizar(TITULO),
             "texto_norm": normalizar(pedaco)},
        )


def downgrade() -> None:
    op.drop_table("pergunta_pendente")
    op.drop_table("trecho")
    op.drop_table("documento")
    op.drop_column("mensagem", "fontes")
