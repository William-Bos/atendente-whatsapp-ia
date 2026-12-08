"""Perguntas frequentes da loja fictícia Aurora Móveis Planejados.

Revision ID: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

FAQS = [
    ("Qual o horário de atendimento?",
     "Nosso showroom e os consultores atendem de *segunda a sexta, das 9h às 18h*, e aos *sábados, das 9h às 13h*. "
     "Por aqui, a assistente virtual responde 24 horas.",
     ["horario", "horarios", "abre", "fecha", "funcionamento", "aberto", "sabado", "domingo", "expediente"]),
    ("Onde fica a loja?",
     "Nosso showroom fica na *Av. das Palmeiras, 1200 – Centro* (endereço fictício desta demonstração). "
     "Tem estacionamento para clientes.",
     ["endereco", "onde fica", "localizacao", "showroom", "loja fisica", "visitar", "estacionamento"]),
    ("O orçamento é gratuito?",
     "Sim! A visita para medir o ambiente e o *projeto 3D são gratuitos* e sem compromisso. "
     "O orçamento sai em até 3 dias úteis depois da medição.",
     ["orcamento", "gratis", "gratuito", "cobra", "custa", "projeto 3d", "medicao", "medir", "visita"]),
    ("Qual o prazo de entrega?",
     "O prazo médio é de *30 a 45 dias úteis* depois da aprovação do projeto, já com a montagem. "
     "Projetos maiores, como a casa inteira, podem levar até 60 dias.",
     ["prazo", "demora", "entrega", "quanto tempo", "dias", "fica pronto", "montagem"]),
    ("Quais as formas de pagamento?",
     "Aceitamos *Pix*, *boleto* e *cartão de crédito em até 12x sem juros*. "
     "No Pix ou boleto à vista tem *5% de desconto*.",
     ["pagamento", "pagar", "pix", "cartao", "boleto", "parcela", "parcelar", "parcelamento", "vezes", "desconto",
      "juros"]),
    ("Qual a garantia?",
     "Todos os móveis têm *5 anos de garantia* contra defeitos de fabricação, e as ferragens têm *garantia vitalícia* "
     "do fabricante.",
     ["garantia", "defeito", "quebrou", "estragou"]),
    ("Qual material vocês usam?",
     "Trabalhamos com *MDF de 18 mm* com acabamento em BP ou laca, e ferragens com amortecedor em portas e gavetas.",
     ["material", "materiais", "mdf", "mdp", "madeira", "acabamento", "laca", "ferragem", "ferragens", "qualidade"]),
    ("Vocês atendem a minha cidade?",
     "Atendemos a capital e a região metropolitana, num raio de *60 km* do showroom, sem custo de deslocamento.",
     ["cidade", "regiao", "atendem", "entregam", "frete", "deslocamento", "bairro", "longe"]),
    ("Fazem assistência técnica?",
     "Sim! Clientes têm assistência técnica própria: é só mandar uma foto do problema e o número do pedido, "
     "que um técnico agenda a visita.",
     ["assistencia", "tecnica", "conserto", "consertar", "regulagem", "ajuste", "porta desalinhada"]),
    ("Dá para ver o preço por metro?",
     "Como cada projeto é sob medida, o valor depende do ambiente e dos acabamentos. Como referência, cozinhas "
     "começam em *R$ 1.800 o metro linear*. O valor exato sai no orçamento gratuito.",
     ["preco", "precos", "valor", "valores", "metro", "metro linear", "quanto custa", "caro", "barato"]),
]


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
