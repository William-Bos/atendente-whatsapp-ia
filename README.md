# Central de atendimento no WhatsApp com IA para clínicas

Uma assistente virtual responde os pacientes no WhatsApp 24 horas, tira dúvidas com as informações da própria clínica e marca a avaliação na agenda. Quando precisa de gente, a conversa vai para a fila do setor certo e chega sozinha a quem está livre. A equipe atende num painel único, e a gestão acompanha tudo em tempo real.

![Início da recepção](docs/prints/01-inicio.png)

## O que resolve

| Problema da recepção | Como o sistema resolve |
| --- | --- |
| Todo mundo responde no mesmo celular | Cada pessoa entra com seu login e cada conversa tem um responsável |
| Paciente caindo com quem não entende do assunto | Filas por setor (recepção, orçamentos, urgência, pós-tratamento) |
| Uma recepcionista afogada e outra parada | Distribuição automática para quem está disponível e com menos conversas |
| Paciente repetindo tudo ao ser transferido | Transferência com resumo da conversa feito pela IA |
| Paciente com dor esperando na fila geral | Palavras como "muita dor" ou "inchado" vão direto para a urgência |
| IA que inventa preço ou dá diagnóstico | A IA só responde com o que a clínica cadastrou e segue as orientações da equipe |
| Recepção ocupada marcando horário | A IA mostra os horários livres e marca sozinha, sem marcar duas pessoas no mesmo horário |
| Mudar a IA sem saber se vai quebrar | Toda orientação nova é testada antes de valer para os pacientes |
| Não saber o que a IA resolve | Relatório de desempenho: quanto resolveu sozinha e por que passou para a equipe |
| A mesma pergunta sem resposta toda semana | A resposta que a equipe deu vira sugestão; um clique ensina a IA |

## Telas

| Conversa com resumo da IA | Rascunho de resposta com a fonte |
| --- | --- |
| ![Conversa](docs/prints/02-conversa.png) | ![Copiloto](docs/prints/03-copiloto.png) |

| Paciente marca a avaliação pelo WhatsApp | Agenda |
| --- | --- |
| ![Agenda pelo WhatsApp](docs/prints/05-agenda-pelo-whatsapp.png) | ![Agenda](docs/prints/07-agenda.png) |

| Equipe e filas | Desempenho da IA |
| --- | --- |
| ![Equipe e filas](docs/prints/06-equipe-filas.png) | ![Desempenho da IA](docs/prints/08-desempenho-ia.png) |

| Orientações da equipe para a IA | Testar antes de publicar |
| --- | --- |
| ![Orientações](docs/prints/10-orientacoes.png) | ![Testar](docs/prints/11-testar-rascunho.png) |

O mesmo sistema se adapta a outros negócios (loja de móveis, imobiliária): nome, horário, setores, equipe e tom de voz são configurados no painel.

**Tecnologias:** Python (FastAPI), React, PostgreSQL e IA com modelos Llama pela Groq, com mais de 140 testes automatizados.

> Demonstração: a clínica Sorriso Pleno, a equipe e os pacientes são fictícios, e o WhatsApp é simulado.

<sub>Documentação técnica: [docs/TECNICO.md](docs/TECNICO.md)</sub>
