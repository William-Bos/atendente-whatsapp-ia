"""Modelos prontos de negócio: o mesmo sistema adaptado a nichos diferentes.

Cada modelo traz o perfil (nome, horário, atendentes, o que o cliente procura,
tom de voz), as perguntas frequentes, um documento para a base de conhecimento e
o roteiro usado para gerar conversas de exemplo. Todas as empresas são fictícias.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ClienteExemplo:
    """Persona do simulador: um cliente com frases prontas para clicar."""

    nome: str
    telefone: str
    roteiro: str
    sugestoes: tuple[str, ...]


@dataclass(frozen=True)
class FilaModelo:
    nome: str
    descricao: str
    cor: str
    interesses: tuple[str, ...] = ()
    padrao: bool = False


@dataclass(frozen=True)
class MembroEquipe:
    nome: str
    usuario: str  # parte do e-mail antes do @
    papel: str  # GESTOR | ATENDENTE
    filas: tuple[str, ...]  # nomes das filas


@dataclass(frozen=True)
class ModeloNegocio:
    codigo: str
    titulo: str  # nome do nicho, para a tela de configurações
    descricao: str
    perfil: dict  # mesmos campos da tabela negocio
    faqs: list[tuple[str, str, list[str]]]
    documento_titulo: str
    documento: str
    # Conversas de exemplo
    perguntas_demo: tuple[str, ...]  # perguntas que a base responde
    sem_resposta_demo: tuple[str, ...]  # perguntas que a base não cobre (viram pendência)
    memorias_demo: tuple[str, ...]  # perguntas frequentes já aprovadas como memória
    conversa_atendente: tuple[str, str, str]  # atendente propõe, cliente aceita, atendente confirma
    clientes: tuple[ClienteExemplo, ...]
    exemplos_teste: tuple[str, ...]  # botões prontos da aba Testar
    dominio: str  # domínio dos e-mails da equipe
    filas: tuple[FilaModelo, ...]
    equipe: tuple[MembroEquipe, ...]
    etiquetas: tuple[tuple[str, str], ...]  # (nome, cor)
    respostas_rapidas: tuple[tuple[str, str, str], ...]  # (atalho, título, texto)
    # Orientações para a IA: (título, instrução, palavras que disparam, fila para onde encaminhar ou None)
    orientacoes: tuple[tuple[str, str, tuple[str, ...], str | None], ...] = ()
    observacao_convertido: str = "Negócio fechado."
    # O que a equipe responde a cada pergunta de sem_resposta_demo (vira sugestão de conteúdo)
    respostas_equipe_demo: tuple[str, ...] = ()
    extras: dict = field(default_factory=dict)


EXPEDIENTE_COMERCIAL = {"0": ["09:00", "18:00"], "1": ["09:00", "18:00"], "2": ["09:00", "18:00"],
                        "3": ["09:00", "18:00"], "4": ["09:00", "18:00"]}

# ---------------------------------------------------------------- móveis planejados

FAQS_MOVEIS = [
    ("Qual o horário de atendimento?",
     "Nosso showroom e os consultores atendem de *segunda a sexta, das 9h às 18h*, e aos *sábados, das 9h às 13h*. "
     "Por aqui, a assistente virtual responde 24 horas.",
     ["horario", "horarios", "abre", "fecha", "funcionamento", "aberto", "sabado", "domingo", "expediente"]),
    ("Onde fica a loja?",
     "Nosso showroom fica na *Av. das Palmeiras, 1200 – Centro*. "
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

MANUAL_MOVEIS = """Etapas do projeto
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

# ---------------------------------------------------------------- clínica odontológica

FAQS_CLINICA = [
    ("Qual o horário de atendimento?",
     "A clínica atende de *segunda a sexta, das 8h às 19h*, e aos *sábados, das 8h às 12h*. "
     "Por aqui, a assistente virtual responde 24 horas.",
     ["horario", "horarios", "abre", "fecha", "funcionamento", "aberto", "sabado", "domingo", "expediente"]),
    ("Onde fica a clínica?",
     "Ficamos na *Rua das Acácias, 450 – sala 302, Centro*, "
     "com estacionamento conveniado no prédio.",
     ["endereco", "onde fica", "localizacao", "clinica fica", "estacionamento", "como chego"]),
    ("Vocês atendem convênio?",
     "Atendemos os convênios *OdontoBem*, *SorriPlan* e *DentalVida*. "
     "Para quem não tem convênio, temos preços de tabela e parcelamento.",
     ["convenio", "convenios", "plano", "plano odontologico", "carteirinha", "cobertura"]),
    ("Quanto custa a avaliação?",
     "A *primeira avaliação é gratuita*: o dentista examina, tira as dúvidas e monta o plano de tratamento "
     "com o orçamento, sem compromisso.",
     ["avaliacao", "consulta", "primeira consulta", "gratis", "gratuita", "custa a consulta", "orcamento"]),
    ("Quanto custa uma limpeza?",
     "A limpeza (profilaxia) com aplicação de flúor custa *R$ 180* no particular e leva cerca de 40 minutos. "
     "Pelos convênios atendidos ela é coberta.",
     ["limpeza", "profilaxia", "tartaro", "fluor", "raspagem"]),
    ("Quais as formas de pagamento?",
     "Aceitamos *Pix*, *débito* e *cartão de crédito em até 10x sem juros*. "
     "Tratamentos acima de R$ 3.000 também podem ser feitos no boleto parcelado.",
     ["pagamento", "pagar", "pix", "cartao", "boleto", "parcela", "parcelar", "parcelamento", "vezes", "juros"]),
    ("Atendem emergência?",
     "Sim! Em caso de *dor forte, dente quebrado ou inchaço*, encaixamos no mesmo dia dentro do horário da clínica. "
     "Fora do horário, deixe a mensagem que a recepção retorna logo cedo.",
     ["emergencia", "urgencia", "dor", "doendo", "quebrou", "inchado", "inchaco", "sangrando"]),
    ("Atendem crianças?",
     "Sim, temos *odontopediatra* às terças e quintas. A primeira consulta é recomendada quando nasce o "
     "primeiro dentinho.",
     ["crianca", "criancas", "filho", "filha", "infantil", "odontopediatra", "bebe"]),
    ("Como funciona o clareamento?",
     "Fazemos o *clareamento caseiro* com moldeira (a partir de R$ 690) e o *de consultório* em 2 sessões "
     "(R$ 1.200). Antes, o dentista avalia se os dentes e a gengiva estão saudáveis.",
     ["clareamento", "clarear", "dente branco", "dentes brancos", "amarelado", "manchado"]),
    ("Posso remarcar ou cancelar a consulta?",
     "Pode sim! É só avisar por aqui com *pelo menos 24 horas de antecedência*. Faltas sem aviso podem gerar "
     "cobrança de R$ 50 no particular.",
     ["remarcar", "cancelar", "desmarcar", "mudar horario", "adiar", "faltar", "nao vou poder ir"]),
]

GUIA_CLINICA_TITULO = "Guia de tratamentos e cuidados"
GUIA_CLINICA = """Ortodontia (aparelho)
Trabalhamos com aparelho fixo metálico, aparelho estético de safira e alinhadores transparentes. \
A documentação ortodôntica (raio-X, fotos e escaneamento) custa R$ 250 e a manutenção do aparelho fixo é mensal. \
O tratamento dura em média de 18 a 30 meses, conforme o caso.

Implantes
O implante é feito em duas etapas: a cirurgia de colocação do pino de titânio e, depois de 3 a 6 meses de \
cicatrização, a instalação da coroa. Pedimos tomografia antes da cirurgia. Usamos implantes com garantia do \
fabricante e acompanhamento anual gratuito no primeiro ano.

Tratamento de canal
O canal é feito com anestesia e localizador eletrônico, normalmente em uma ou duas sessões de cerca de 1 hora. \
Depois do canal, o dente costuma precisar de uma restauração reforçada ou coroa para não quebrar.

Cuidados depois da extração
Nas primeiras 24 horas, não faça bochecho, não cuspa com força, não fume e evite alimentos quentes. Use gelo \
no rosto por 20 minutos a cada hora no primeiro dia. Se o sangramento não parar, entre em contato.

Cuidados depois do clareamento
Durante o clareamento e por 48 horas depois, evite café, vinho tinto, refrigerante de cola, açaí, beterraba e \
molho de tomate. Um pouco de sensibilidade é normal e passa em poucos dias.

Lentes de contato dental e facetas
Fazemos facetas em resina e lentes de contato em porcelana. O planejamento começa com fotos e um ensaio no \
próprio sorriso (mock-up) antes de qualquer desgaste. A durabilidade média da porcelana é de 10 a 15 anos.

Biossegurança
Todos os instrumentos são esterilizados em autoclave com controle por lote, e usamos materiais descartáveis \
sempre que possível."""

# ---------------------------------------------------------------- imobiliária

FAQS_IMOBILIARIA = [
    ("Qual o horário de atendimento?",
     "Nossos corretores atendem de *segunda a sexta, das 9h às 18h*, e aos *sábados, das 9h às 14h*. "
     "Visitas aos imóveis também podem ser marcadas no fim de semana.",
     ["horario", "horarios", "abre", "fecha", "funcionamento", "aberto", "sabado", "domingo", "expediente"]),
    ("Onde fica a imobiliária?",
     "Nosso escritório fica na *Av. Brasil, 890 – Centro*.",
     ["endereco", "onde fica", "localizacao", "escritorio", "imobiliaria fica"]),
    ("Quais documentos preciso para alugar?",
     "Para alugar, pedimos *RG, CPF, comprovante de renda* (cerca de 3 vezes o valor do aluguel) e "
     "*comprovante de residência*. A análise de cadastro sai em até 48 horas.",
     ["documento", "documentos", "papelada", "comprovante", "renda", "cadastro", "analise"]),
    ("Preciso de fiador?",
     "Não necessariamente! Aceitamos *fiador com imóvel*, *seguro-fiança*, *título de capitalização* ou "
     "*caução de 3 aluguéis*. O mais escolhido hoje é o seguro-fiança.",
     ["fiador", "fianca", "seguro fianca", "caucao", "garantia locaticia", "capitalizacao"]),
    ("Vocês ajudam com financiamento?",
     "Sim! Fazemos a *simulação de financiamento* nos principais bancos e acompanhamos todo o processo, "
     "inclusive com *uso do FGTS* quando o imóvel e o comprador se enquadram.",
     ["financiamento", "financiar", "banco", "credito", "fgts", "simulacao", "entrada", "parcelas"]),
    ("Quanto custa avaliar meu imóvel?",
     "A *avaliação para venda ou locação é gratuita* quando o imóvel fica com a gente. "
     "Um corretor visita, fotografa e indica o valor de mercado.",
     ["avaliar", "avaliacao", "quanto vale", "valor de mercado", "vender meu", "anunciar"]),
    ("Qual a comissão de venda?",
     "A comissão é de *6% sobre o valor da venda*, paga pelo vendedor só quando o negócio fecha. "
     "Para locação, cobramos o primeiro aluguel e 8% de taxa de administração mensal.",
     ["comissao", "taxa", "administracao", "porcentagem", "quanto cobram", "honorarios"]),
    ("Posso visitar o imóvel?",
     "Pode sim! As visitas são *acompanhadas por um corretor* e podem ser marcadas de segunda a sábado. "
     "Me diga o imóvel e os horários que você prefere.",
     ["visita", "visitar", "conhecer", "ver o imovel", "agendar visita", "marcar visita"]),
    ("Aceitam pet no aluguel?",
     "A maioria dos nossos imóveis aceita pets. Em apartamento, vale também a regra do condomínio, "
     "que o corretor confirma antes da visita.",
     ["pet", "pets", "cachorro", "gato", "animal", "animais"]),
    ("Quais bairros vocês atendem?",
     "Trabalhamos com imóveis em toda a cidade e região, com mais opções no *Centro*, *Jardim América* e "
     "*Vila Nova*.",
     ["bairro", "bairros", "regiao", "cidade", "atendem", "zona", "perto"]),
]

GUIA_IMOBILIARIA_TITULO = "Guia de compra, venda e locação"
GUIA_IMOBILIARIA = """Etapas da compra
1) Visita e escolha do imóvel. 2) Proposta por escrito ao proprietário. 3) Análise da documentação do imóvel \
e do vendedor (matrícula, certidões e IPTU). 4) Assinatura do contrato de compra e venda e pagamento do sinal. \
5) Financiamento ou pagamento à vista. 6) Escritura e registro no cartório de imóveis.

Custos de quem compra
Além do valor do imóvel, reserve de 4% a 5% para o ITBI, a escritura e o registro em cartório. No \
financiamento, o banco cobra ainda a avaliação do imóvel e as taxas de contrato. O ITBI pode ser parcelado \
em algumas prefeituras.

Uso do FGTS
O FGTS pode ser usado na entrada ou para amortizar as parcelas quando o comprador tem pelo menos 3 anos de \
trabalho com carteira assinada, não tem outro imóvel na mesma cidade e o imóvel é residencial e para moradia.

Contrato de locação
O contrato residencial é de 30 meses, com reajuste anual pelo IPCA. Na saída antes do prazo, a multa é \
proporcional ao tempo que falta. A vistoria de entrada e de saída é feita com fotos e assinada pelas duas partes.

Reformas e manutenção no aluguel
Pequenos reparos do dia a dia (lâmpada, torneira, sifão) são do inquilino. Problemas estruturais, \
infiltração vinda de fora e telhado são do proprietário. Reformas só com autorização por escrito.

Imóveis na planta e lançamentos
Trabalhamos com lançamentos de construtoras parceiras, com entrada parcelada durante a obra e correção pelo \
INCC. A entrega costuma levar de 24 a 36 meses e o financiamento bancário começa na entrega das chaves.

Venda com a imobiliária
Para vender, o proprietário assina uma autorização de venda. Cuidamos das fotos profissionais, do anúncio nos \
portais, das visitas e da negociação, e conferimos a documentação do comprador antes do contrato."""


MODELOS: dict[str, ModeloNegocio] = {
    "moveis": ModeloNegocio(
        codigo="moveis",
        titulo="Móveis planejados",
        descricao="Loja de móveis sob medida: o cliente escolhe o ambiente, tira dúvidas e marca a medição.",
        perfil={
            "nome": "Aurora Móveis Planejados",
            "segmento": "loja de móveis planejados",
            "tom_de_voz": "Simpático e próximo, com frases curtas e no máximo um emoji por mensagem.",
            "cargo_atendente": "consultor(a)",
            "emoji": "🛋️",
            "apresentacao": "Tiro dúvidas sobre prazos, pagamento, garantia e como funciona o projeto.",
            "pergunta_menu": "Qual ambiente você quer planejar?",
            "resposta_interesse": "Boa escolha! Fazemos *{interesse}* sob medida, com projeto 3D sem custo. "
                                  "Pode me perguntar sobre prazo, pagamento, garantia ou materiais. "
                                  "Se preferir, já chamo um consultor para marcar a medição.",
            "expediente": {**EXPEDIENTE_COMERCIAL, "5": ["09:00", "13:00"]},
            "interesses": [
                {"codigo": "cozinha", "rotulo": "Cozinha", "palavras": ["cozinha", "cozinhas", "armario de cozinha"]},
                {"codigo": "dormitorio", "rotulo": "Dormitório",
                 "palavras": ["dormitorio", "quarto", "guarda roupa", "guarda roupas", "cama"]},
                {"codigo": "closet", "rotulo": "Closet", "palavras": ["closet"]},
                {"codigo": "banheiro", "rotulo": "Banheiro", "palavras": ["banheiro", "gabinete", "lavabo"]},
                {"codigo": "sala", "rotulo": "Sala e home theater",
                 "palavras": ["sala", "rack", "painel de tv", "home theater", "estante"]},
                {"codigo": "home_office", "rotulo": "Home office",
                 "palavras": ["home office", "escritorio", "escrivaninha", "mesa de trabalho"]},
                {"codigo": "area_servico", "rotulo": "Área de serviço", "palavras": ["lavanderia", "area de servico"]},
            ],
        },
        faqs=FAQS_MOVEIS,
        documento_titulo="Manual de produtos e serviços",
        documento=MANUAL_MOVEIS,
        perguntas_demo=("Qual o prazo de entrega?", "Vocês parcelam no cartão?", "O orçamento é grátis?",
                        "Qual a garantia?", "Onde fica a loja?", "Quanto custa o metro linear?",
                        "Qual material vocês usam?", "Atendem minha cidade?"),
        sem_resposta_demo=("Vocês vendem colchão?", "Tem sofá retrátil?", "Fazem cortina ou persiana?"),
        respostas_equipe_demo=(
            "Colchão não vendemos, trabalhamos só com móveis planejados.",
            "Sofá não fabricamos, mas fazemos o painel e o rack sob medida para combinar com o seu.",
            "Cortina e persiana não, mas indicamos um parceiro que instala junto com os móveis.",
        ),
        memorias_demo=("Qual o prazo de entrega?", "Qual a garantia?", "Quais as formas de pagamento?"),
        conversa_atendente=("Posso agendar a medição esta semana?", "Pode ser quinta de manhã",
                            "Combinado! Quinta às 10h. 😊"),
        observacao_convertido="Medição feita, projeto aprovado.",
        clientes=(
            ClienteExemplo("Mariana Costa", "5511987650001", "IA resolve sozinha",
                           ("oi", "Qual o prazo de entrega?", "Dá pra parcelar no cartão?", "obrigada!")),
            ClienteExemplo("Rafael Lima", "5511987650002", "Pede um consultor",
                           ("Quanto custa uma cozinha planejada?", "Quero falar com um consultor",
                            "Moro no Jardim Europa")),
            ClienteExemplo("Juliana Prado", "5511987650003", "Documento responde; depois a IA não sabe",
                           ("Me chamo Juliana, quero um closet", "Vocês fazem painel ripado?",
                            "Vocês vendem colchão?", "E sofá retrátil?")),
        ),
        exemplos_teste=("Vocês fazem painel ripado?", "Posso cancelar depois de assinar?", "Qual a garantia?",
                        "Vendem colchão?"),
        dominio="auroramoveis.com.br",
        filas=(FilaModelo("Atendimento", "Todas as conversas da loja", "azul", padrao=True),),
        equipe=(
            MembroEquipe("Rodrigo Alves", "rodrigo", "GESTOR", ("Atendimento",)),
            MembroEquipe("Ana", "ana", "ATENDENTE", ("Atendimento",)),
            MembroEquipe("Bruno", "bruno", "ATENDENTE", ("Atendimento",)),
            MembroEquipe("Carla", "carla", "ATENDENTE", ("Atendimento",)),
        ),
        etiquetas=(("Orçamento enviado", "ambar"), ("Medição marcada", "verde"), ("Retornar", "roxo")),
        respostas_rapidas=(("medicao", "Agendar medição", "Posso agendar a medição esta semana? Qual o melhor dia?"),),
    ),
    "clinica": ModeloNegocio(
        codigo="clinica",
        titulo="Clínica odontológica",
        descricao="Clínica que agenda avaliações: a IA tira dúvidas de convênio e tratamentos e a recepção marca.",
        perfil={
            "nome": "Sorriso Pleno Odontologia",
            "segmento": "clínica odontológica",
            "tom_de_voz": "Acolhedor e tranquilo, transmitindo segurança. Nunca dê diagnóstico: "
                          "oriente a marcar uma avaliação.",
            "cargo_atendente": "da recepção",
            "emoji": "🦷",
            "apresentacao": "Tiro dúvidas sobre convênios, valores, tratamentos e cuidados.",
            "pergunta_menu": "Qual atendimento você procura?",
            "resposta_interesse": "Certo! Anotei que você procura *{interesse}*. A primeira avaliação é gratuita. "
                                  "Pode me perguntar sobre valores, convênios ou o tratamento, "
                                  "ou já chamo a recepção para marcar um horário.",
            "expediente": {"0": ["08:00", "19:00"], "1": ["08:00", "19:00"], "2": ["08:00", "19:00"],
                           "3": ["08:00", "19:00"], "4": ["08:00", "19:00"], "5": ["08:00", "12:00"]},
            "agendamento_online": True,
            "interesses": [
                {"codigo": "avaliacao", "rotulo": "Avaliação / check-up",
                 "palavras": ["avaliacao", "check up", "checkup", "consulta", "revisao"]},
                {"codigo": "limpeza", "rotulo": "Limpeza", "palavras": ["limpeza", "profilaxia", "tartaro"]},
                {"codigo": "clareamento", "rotulo": "Clareamento", "palavras": ["clareamento", "clarear"]},
                {"codigo": "ortodontia", "rotulo": "Aparelho / ortodontia",
                 "palavras": ["aparelho", "ortodontia", "alinhador", "alinhadores"]},
                {"codigo": "implante", "rotulo": "Implante", "palavras": ["implante", "implantes", "protese"]},
                {"codigo": "canal", "rotulo": "Tratamento de canal", "palavras": ["canal"]},
                {"codigo": "estetica", "rotulo": "Lentes e facetas",
                 "palavras": ["lente", "lentes", "faceta", "facetas"]},
                {"codigo": "emergencia", "rotulo": "Dor / emergência",
                 "palavras": ["emergencia", "urgencia", "dor de dente"]},
            ],
        },
        faqs=FAQS_CLINICA,
        documento_titulo=GUIA_CLINICA_TITULO,
        documento=GUIA_CLINICA,
        perguntas_demo=("Vocês atendem convênio?", "Quanto custa a avaliação?", "Quanto custa uma limpeza?",
                        "Parcelam no cartão?", "Onde fica a clínica?", "Atendem crianças?",
                        "Como funciona o clareamento?", "Posso remarcar a consulta?"),
        sem_resposta_demo=("Vocês fazem harmonização facial?", "Tem plantão no domingo?",
                           "Fazem cirurgia de siso com sedação?"),
        respostas_equipe_demo=(
            "Fazemos sim! A harmonização (botox e preenchimento) é feita pela Dra. Helena. "
            "Primeiro passa por uma avaliação gratuita para ver o que combina com você.",
            "Aos domingos não abrimos, mas para urgência de dor temos plantão por telefone: (21) 4000-1234.",
            "Fazemos sim. A extração de siso com sedação consciente é feita pelo Dr. Lucas, com avaliação e "
            "raio-x antes.",
        ),
        memorias_demo=("Vocês atendem convênio?", "Quanto custa a avaliação?", "Quais as formas de pagamento?"),
        conversa_atendente=("Tenho horário amanhã às 15h ou quinta às 9h. Qual prefere?", "Quinta às 9h",
                            "Agendado! Quinta às 9h com a Dra. Helena. 😊"),
        observacao_convertido="Avaliação realizada, tratamento iniciado.",
        clientes=(
            ClienteExemplo("Mariana Costa", "5511987650001", "IA resolve sozinha",
                           ("oi", "Vocês atendem convênio?", "Quanto custa uma limpeza?", "obrigada!")),
            ClienteExemplo("Rafael Lima", "5511987650002", "Quer marcar com a recepção",
                           ("Estou com dor de dente", "Quero marcar um horário com uma atendente",
                            "Pode ser amanhã à tarde")),
            ClienteExemplo("Juliana Prado", "5511987650003", "Documento responde; depois a IA não sabe",
                           ("Me chamo Juliana, quero colocar aparelho", "Quanto tempo dura o tratamento com aparelho?",
                            "Vocês fazem harmonização facial?", "E botox?")),
            ClienteExemplo("Pedro Alves", "5511987650004", "Marca a avaliação sozinho pela IA",
                           ("oi", "Quero marcar uma avaliação")),
            ClienteExemplo("Carla Nunes", "5511987650005", "Dor forte vai direto para a Urgência",
                           ("Estou com muita dor no dente, está inchado",)),
        ),
        exemplos_teste=("Quanto tempo dura o aparelho?", "O que não posso comer depois do clareamento?",
                        "Vocês atendem convênio?", "Fazem harmonização facial?"),
        dominio="sorrisopleno.com.br",
        filas=(
            FilaModelo("Recepção", "Agendamentos, remarcações e dúvidas gerais", "azul",
                       ("avaliacao", "limpeza", "clareamento", "estetica"), padrao=True),
            FilaModelo("Orçamentos", "Planos de tratamento, valores, convênio e parcelamento", "ambar",
                       ("implante", "ortodontia")),
            FilaModelo("Urgência", "Dor, dente quebrado, inchaço: encaixe no mesmo dia", "vermelho",
                       ("emergencia", "canal")),
            FilaModelo("Pós-tratamento", "Acompanhamento depois de cirurgia, canal ou clareamento", "verde"),
        ),
        equipe=(
            MembroEquipe("Dra. Helena Martins", "helena", "GESTOR",
                         ("Recepção", "Orçamentos", "Urgência", "Pós-tratamento")),
            MembroEquipe("Fernanda Rocha", "fernanda", "ATENDENTE", ("Recepção", "Urgência")),
            MembroEquipe("Priscila Andrade", "priscila", "ATENDENTE", ("Recepção", "Pós-tratamento")),
            MembroEquipe("Lucas Moreira", "lucas", "ATENDENTE", ("Orçamentos", "Urgência")),
        ),
        etiquetas=(
            ("Primeira consulta", "verde"), ("Orçamento enviado", "ambar"), ("Convênio", "azul"),
            ("Particular", "cinza"), ("Retorno", "roxo"), ("Faltou", "vermelho"),
        ),
        respostas_rapidas=(
            ("horarios", "Horários livres", "Tenho estes horários para a sua avaliação: amanhã às 15h ou quinta às 9h. "
             "Qual fica melhor para você?"),
            ("confirmar", "Confirmar consulta", "Consulta confirmada! Chegue 10 minutos antes e traga um documento "
             "com foto e a carteirinha do convênio, se tiver. Até lá! 😊"),
            ("endereco", "Endereço", "Ficamos na Rua das Acácias, 450 – sala 302, Centro, com estacionamento "
             "conveniado no prédio."),
            ("pix", "Pagamento por Pix", "Pode fazer o Pix para a chave financeiro@sorrisopleno.com.br e me mandar o "
             "comprovante por aqui, por favor."),
            ("orcamento", "Orçamento", "Seu plano de tratamento ficou pronto. Posso te mandar os valores e as opções "
             "de parcelamento por aqui?"),
            ("posextracao", "Cuidados pós-extração", "Nas primeiras 24 horas: nada de bochecho, cuspir com força, "
             "fumar ou comer coisas quentes. Use gelo no rosto 20 minutos a cada hora. Qualquer sangramento que "
             "não pare, me chame aqui."),
        ),
        orientacoes=(
            ("Dor forte vai direto para a Urgência",
             "Se o paciente falar de dor forte, dente quebrado, inchaço ou sangramento, não tente resolver: "
             "encaminhe para a fila Urgência.",
             ("dor forte", "muita dor", "dente quebrou", "quebrei o dente", "dente quebrado", "inchado", "inchaco",
              "sangrando", "sangramento"), "Urgência"),
            ("Nunca dar diagnóstico nem indicar remédio",
             "Não diga o que o paciente tem e não indique remédio ou dose. Oriente a marcar uma avaliação com o "
             "dentista.", (), None),
            ("Preço de tratamento só depois da avaliação",
             "Implante, aparelho e lentes só têm valor fechado depois da avaliação. Diga que a avaliação é gratuita "
             "e ofereça os horários livres.", (), None),
            ("Pedido de parcelamento ou desconto vai para Orçamentos",
             "Se o paciente quiser negociar desconto ou parcelamento de um tratamento, encaminhe para Orçamentos.",
             ("desconto", "negociar", "parcelar o tratamento", "parcelar o implante", "parcelar o aparelho"),
             "Orçamentos"),
        ),
    ),
    "imobiliaria": ModeloNegocio(
        codigo="imobiliaria",
        titulo="Imobiliária",
        descricao="Imobiliária de venda e locação: a IA qualifica o lead e passa para um corretor marcar a visita.",
        perfil={
            "nome": "Morada Nova Imóveis",
            "segmento": "imobiliária de venda e locação",
            "tom_de_voz": "Profissional e objetivo, mas cordial. Sempre convide para uma visita ou "
                          "para falar com um corretor.",
            "cargo_atendente": "corretor(a)",
            "emoji": "🏠",
            "apresentacao": "Tiro dúvidas sobre aluguel, compra, financiamento e documentos.",
            "pergunta_menu": "O que você está procurando?",
            "resposta_interesse": "Perfeito! Anotei: *{interesse}*. Pode me perguntar sobre documentos, "
                                  "financiamento ou custos, ou já chamo um corretor para te mostrar as opções.",
            "expediente": {**EXPEDIENTE_COMERCIAL, "5": ["09:00", "14:00"]},
            "interesses": [
                {"codigo": "comprar_apto", "rotulo": "Comprar apartamento",
                 "palavras": ["comprar apartamento", "comprar um apartamento", "comprar apto"]},
                {"codigo": "comprar_casa", "rotulo": "Comprar casa",
                 "palavras": ["comprar casa", "comprar uma casa"]},
                {"codigo": "alugar", "rotulo": "Alugar imóvel",
                 "palavras": ["alugar", "aluguel", "locacao", "locar"]},
                {"codigo": "vender", "rotulo": "Vender meu imóvel",
                 "palavras": ["vender meu", "vender minha", "vender o meu", "anunciar meu"]},
                {"codigo": "lancamentos", "rotulo": "Lançamentos na planta",
                 "palavras": ["lancamento", "lancamentos", "na planta"]},
                {"codigo": "comercial", "rotulo": "Imóvel comercial",
                 "palavras": ["comercial", "sala comercial", "galpao", "ponto comercial"]},
            ],
        },
        faqs=FAQS_IMOBILIARIA,
        documento_titulo=GUIA_IMOBILIARIA_TITULO,
        documento=GUIA_IMOBILIARIA,
        perguntas_demo=("Preciso de fiador?", "Quais documentos preciso para alugar?",
                        "Vocês ajudam com financiamento?", "Qual a comissão de venda?", "Aceitam pet?",
                        "Posso visitar o imóvel?", "Quais bairros vocês atendem?", "Quanto custa avaliar meu imóvel?"),
        sem_resposta_demo=("Vocês fazem temporada pelo Airbnb?", "Tem terreno rural?",
                           "Aceitam permuta com carro?"),
        respostas_equipe_demo=(
            "Temporada não, trabalhamos com locação a partir de 12 meses.",
            "Rural não temos no momento, só terrenos urbanos em condomínio.",
            "Permuta com carro depende do proprietário. Posso consultar no imóvel que você gostou.",
        ),
        memorias_demo=("Preciso de fiador?", "Vocês ajudam com financiamento?", "Qual a comissão de venda?"),
        conversa_atendente=("Separei 3 opções no seu perfil. Podemos visitar no sábado de manhã?",
                            "Sábado às 10h está ótimo", "Combinado! Te encontro no primeiro imóvel às 10h. 😊"),
        observacao_convertido="Visita feita, proposta aceita.",
        clientes=(
            ClienteExemplo("Mariana Costa", "5511987650001", "IA resolve sozinha",
                           ("oi", "Preciso de fiador?", "Aceitam pet?", "obrigada!")),
            ClienteExemplo("Rafael Lima", "5511987650002", "Pede um corretor",
                           ("Quero comprar apartamento de 2 quartos", "Quero falar com um corretor",
                            "Até 400 mil")),
            ClienteExemplo("Juliana Prado", "5511987650003", "Documento responde; depois a IA não sabe",
                           ("Me chamo Juliana, quero comprar casa", "Quanto vou gastar com ITBI e escritura?",
                            "Vocês fazem temporada pelo Airbnb?", "Tem terreno rural?")),
        ),
        exemplos_teste=("Posso usar o FGTS?", "Quanto custa a escritura?", "Preciso de fiador?",
                        "Aceitam permuta com carro?"),
        dominio="moradanova.com.br",
        filas=(
            FilaModelo("Vendas", "Compra de imóveis e lançamentos", "azul",
                       ("comprar_apto", "comprar_casa", "lancamentos", "comercial"), padrao=True),
            FilaModelo("Locação", "Aluguel e documentação", "verde", ("alugar",)),
            FilaModelo("Captação", "Quem quer vender ou anunciar", "ambar", ("vender",)),
        ),
        equipe=(
            MembroEquipe("Marta Souza", "marta", "GESTOR", ("Vendas", "Locação", "Captação")),
            MembroEquipe("Roberto", "roberto", "ATENDENTE", ("Vendas", "Captação")),
            MembroEquipe("Sílvia", "silvia", "ATENDENTE", ("Locação",)),
            MembroEquipe("Tiago", "tiago", "ATENDENTE", ("Vendas",)),
        ),
        etiquetas=(("Visita marcada", "verde"), ("Proposta enviada", "ambar"), ("Financiamento", "azul")),
        respostas_rapidas=(("visita", "Marcar visita", "Podemos visitar no sábado de manhã? Qual horário fica bom?"),),
    ),
}

MODELO_PADRAO = "clinica"
