"""Equipe com login, filas por setor, etiquetas, respostas rápidas e transferências.

Cria a estrutura do modelo de negócio atual (filas, equipe, etiquetas) e liga as
conversas que já estavam com alguém ao atendente de mesmo nome.

Revision ID: 0006
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import Session

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "fila",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nome", sa.String(60), nullable=False, unique=True),
        sa.Column("descricao", sa.String(200)),
        sa.Column("cor", sa.String(20), nullable=False, server_default="azul"),
        sa.Column("ordem", sa.Integer, nullable=False, server_default="0"),
        sa.Column("interesses", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("padrao", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("ativa", sa.Boolean, nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "atendente",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nome", sa.String(60), nullable=False),
        sa.Column("email", sa.String(120), nullable=False, unique=True),
        sa.Column("senha_hash", sa.String(200), nullable=False),
        sa.Column("papel", sa.String(20), nullable=False, server_default="ATENDENTE"),
        sa.Column("status", sa.String(20), nullable=False, server_default="OFFLINE"),
        sa.Column("limite_conversas", sa.Integer, nullable=False, server_default="5"),
        sa.Column("ativo", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("ultima_atribuicao_em", sa.DateTime(timezone=True)),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "atendente_fila",
        sa.Column("atendente_id", sa.Integer, sa.ForeignKey("atendente.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("fila_id", sa.Integer, sa.ForeignKey("fila.id", ondelete="CASCADE"), primary_key=True),
    )
    op.create_table(
        "sessao_login",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column("atendente_id", sa.Integer, sa.ForeignKey("atendente.id", ondelete="CASCADE"), nullable=False,
                  index=True),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "etiqueta",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nome", sa.String(40), nullable=False, unique=True),
        sa.Column("cor", sa.String(20), nullable=False, server_default="cinza"),
    )
    op.create_table(
        "resposta_rapida",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("atalho", sa.String(30), nullable=False, unique=True),
        sa.Column("titulo", sa.String(80), nullable=False),
        sa.Column("texto", sa.Text, nullable=False),
    )
    op.create_table(
        "conversa_etiqueta",
        sa.Column("conversa_id", sa.Integer, sa.ForeignKey("conversa.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("etiqueta_id", sa.Integer, sa.ForeignKey("etiqueta.id", ondelete="CASCADE"), primary_key=True),
    )
    op.add_column("conversa", sa.Column("fila_id", sa.Integer, sa.ForeignKey("fila.id", ondelete="SET NULL")))
    op.add_column("conversa", sa.Column("atendente_id", sa.Integer,
                                        sa.ForeignKey("atendente.id", ondelete="SET NULL")))
    op.add_column("conversa", sa.Column("atribuida_em", sa.DateTime(timezone=True)))
    op.create_index("ix_conversa_atendente_id", "conversa", ["atendente_id"])
    op.add_column("evento_conversa", sa.Column("para_atendente", sa.String(60)))
    op.add_column("evento_conversa", sa.Column("fila", sa.String(60)))
    op.add_column("evento_conversa", sa.Column("detalhe", sa.Text))

    # Estrutura do modelo de negócio atual
    from app.dominio.modelos_negocio import MODELO_PADRAO, MODELOS
    from app.servicos.operacao import semear_operacao

    conexao = op.get_bind()
    codigo = conexao.scalar(sa.text("SELECT modelo FROM negocio WHERE id = 1")) or MODELO_PADRAO
    with Session(bind=conexao) as sessao:
        semear_operacao(sessao, MODELOS.get(codigo, MODELOS[MODELO_PADRAO]), com_orientacoes=False)
        sessao.flush()

    conexao.execute(sa.text("""
        UPDATE conversa c SET atendente_id = a.id, atribuida_em = c.ultima_mensagem_em
        FROM atendente a WHERE c.atendente IS NOT NULL AND split_part(a.nome, ' ', 1) = c.atendente
    """))
    conexao.execute(sa.text("""
        UPDATE conversa SET fila_id = (SELECT id FROM fila WHERE padrao ORDER BY id LIMIT 1)
        WHERE estado IN ('FILA', 'HUMANO')
    """))
    conexao.execute(sa.text("UPDATE negocio SET dados = (dados::jsonb - 'atendentes')::json"))
    op.drop_column("conversa", "atendente")


def downgrade() -> None:
    op.add_column("conversa", sa.Column("atendente", sa.String(60)))
    op.drop_index("ix_conversa_atendente_id", "conversa")
    for coluna in ("atribuida_em", "atendente_id", "fila_id"):
        op.drop_column("conversa", coluna)
    for coluna in ("detalhe", "fila", "para_atendente"):
        op.drop_column("evento_conversa", coluna)
    for tabela in ("conversa_etiqueta", "resposta_rapida", "etiqueta", "sessao_login", "atendente_fila",
                   "atendente", "fila"):
        op.drop_table(tabela)
