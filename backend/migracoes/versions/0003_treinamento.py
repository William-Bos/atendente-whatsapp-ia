"""Treinamento da IA: documentos, trechos com busca em português e perguntas pendentes.

Revision ID: 0003
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import TSVECTOR

from app.ia.texto import normalizar
from app.servicos.conhecimento import dividir_em_trechos

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TITULO = "Manual de produtos e serviços"
MANUAL = """Etapas do projeto
1) Conversa inicial pelo WhatsApp ou no showroom. 2) Visita técnica gratuita para medir o ambiente. \
3) Apresentação do projeto 3D em até 7 dias úteis, com até duas rodadas de ajustes sem custo. \
4) Assinatura do contrato e pagamento da entrada. 5) Produção na fábrica própria. 6) Entrega e montagem \
pela nossa equipe, sem terceirizar. 7) Vistoria final com o cliente.

Painéis ripados e marcenaria decorativa
Fazemos painel ripado em MDF para sala, quarto e hall de entrada, com ripas de 3 cm ou 5 cm, nos \
acabamentos freijó, carvalho, nogueira ou laca preta. O painel pode ter iluminação em fita de LED embutida.

Portas e acabamentos especiais
Temos portas de correr com perfil de alumínio e vidro reflecta bronze, fumê ou incolor, muito usadas em \
closets e roupeiros. Também fazemos portas com puxador cava (sem puxador aparente), puxadores em perfil \
preto fosco ou dourado e acabamento em laca fosca em mais de 40 cores.

Iluminação
Oferecemos fita de LED em nichos, prateleiras e embaixo dos armários aéreos da cozinha, com sensor de \
abertura de porta no closet. A instalação elétrica já precisa ter um ponto próximo; nossa equipe indica onde.

Bancadas e pedras
Não fabricamos pedras, mas indicamos marmorarias parceiras para bancadas de granito, quartzo ou porcelanato. \
A medição da pedra é feita depois que os móveis da cozinha estão montados.

Eletrodomésticos
Não vendemos eletrodomésticos. O projeto já considera as medidas do forno, cooktop, micro-ondas e geladeira \
que o cliente informar, inclusive forno de embutir e adega.

Móveis comerciais
Também fazemos móveis para consultórios, escritórios e pequenas lojas, como balcão de recepção, estantes e \
armários de arquivo, com o mesmo prazo e garantia dos móveis residenciais.

Cancelamento e alterações
Depois da assinatura, alterações no projeto podem ser feitas sem custo até a liberação para produção \
(cerca de 5 dias úteis). Em caso de desistência antes da produção, devolvemos o valor pago descontando 10% \
de custos do projeto. Depois que a produção começa, não é possível cancelar.

Cuidados e limpeza
Limpe os móveis com pano macio levemente úmido e sabão neutro. Evite álcool, produtos abrasivos e esponja \
de aço. Em laca, use apenas pano de microfibra."""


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
