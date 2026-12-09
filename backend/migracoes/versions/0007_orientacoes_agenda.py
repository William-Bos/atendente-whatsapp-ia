"""Orientações da IA (regras da equipe) e agenda de consultas.

Um índice único parcial impede duas consultas marcadas no mesmo horário, mesmo
com dois pacientes escolhendo ao mesmo tempo.

Revision ID: 0007
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.orm import Session

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "orientacao",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("titulo", sa.String(100), nullable=False),
        sa.Column("instrucao", sa.Text, nullable=False),
        sa.Column("gatilhos", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("fila_id", sa.Integer, sa.ForeignKey("fila.id", ondelete="SET NULL")),
        sa.Column("ativa", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("usos", sa.Integer, nullable=False, server_default="0"),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "agendamento",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("lead_id", sa.Integer, sa.ForeignKey("lead.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("conversa_id", sa.Integer, sa.ForeignKey("conversa.id", ondelete="SET NULL")),
        sa.Column("inicio", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("servico", sa.String(60), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="AGENDADO"),
        sa.Column("criado_por", sa.String(60), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("uq_agendamento_horario", "agendamento", ["inicio"], unique=True,
                    postgresql_where=sa.text("status = 'AGENDADO'"))

    from app.dominio.modelos_negocio import MODELO_PADRAO, MODELOS
    from app.servicos.operacao import semear_orientacoes

    conexao = op.get_bind()
    codigo = conexao.scalar(sa.text("SELECT modelo FROM negocio WHERE id = 1")) or MODELO_PADRAO
    modelo = MODELOS.get(codigo, MODELOS[MODELO_PADRAO])
    with Session(bind=conexao) as sessao:
        semear_orientacoes(sessao, modelo)
        sessao.flush()
    if modelo.perfil.get("agendamento_online"):
        conexao.execute(sa.text(
            "UPDATE negocio SET dados = (dados::jsonb || '{\"agendamento_online\": true}'::jsonb)::json"))


def downgrade() -> None:
    op.drop_index("uq_agendamento_horario", "agendamento")
    op.drop_table("agendamento")
    op.drop_table("orientacao")
