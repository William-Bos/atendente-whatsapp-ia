"""Perfil do negócio que o atendimento representa (nome, horário, interesses, tom de voz).

Vem da tabela `negocio` (uma linha só) e pode ser trocado pela tela de
configurações ou por um dos modelos prontos (móveis, clínica, imobiliária).
"""

from dataclasses import dataclass
from datetime import time

from app.dominio.horario import Expediente, descrever_expediente


@dataclass(frozen=True)
class Interesse:
    codigo: str
    rotulo: str
    palavras: tuple[str, ...]  # palavras que indicam esse interesse na mensagem (sem acento)


@dataclass(frozen=True)
class PerfilNegocio:
    modelo: str
    nome: str
    segmento: str
    tom_de_voz: str
    cargo_atendente: str
    emoji: str
    apresentacao: str
    pergunta_menu: str
    resposta_interesse: str
    expediente: Expediente
    interesses: tuple[Interesse, ...]
    agendamento_online: bool = False  # a IA oferece horários livres e marca a consulta sozinha

    @property
    def rotulos(self) -> dict[str, str]:
        return {i.codigo: i.rotulo for i in self.interesses}

    @property
    def sinonimos(self) -> dict[str, tuple[str, ...]]:
        return {i.codigo: i.palavras for i in self.interesses}

    @property
    def descricao_horario(self) -> str:
        return descrever_expediente(self.expediente)


def dados_para_ia(perfil: PerfilNegocio) -> dict:
    """Campos do ContextoIA que vêm do perfil do negócio."""
    return {
        "nome_loja": perfil.nome,
        "interesses": perfil.rotulos,
        "sinonimos": perfil.sinonimos,
        "segmento": perfil.segmento,
        "tom_de_voz": perfil.tom_de_voz,
        "resposta_interesse": perfil.resposta_interesse,
        "agendamento_online": perfil.agendamento_online,
    }


def expediente_de_json(dados: dict) -> Expediente:
    """{"0": ["09:00", "18:00"], ...} -> {0: (time(9), time(18)), ...}"""
    return {int(dia): (time.fromisoformat(abre), time.fromisoformat(fecha)) for dia, (abre, fecha) in dados.items()}


def expediente_para_json(expediente: Expediente) -> dict:
    return {str(d): [a.strftime("%H:%M"), f.strftime("%H:%M")] for d, (a, f) in sorted(expediente.items())}


def perfil_de_dados(dados: dict) -> PerfilNegocio:
    return PerfilNegocio(
        modelo=dados.get("modelo") or "personalizado",
        nome=dados["nome"],
        segmento=dados["segmento"],
        tom_de_voz=dados["tom_de_voz"],
        cargo_atendente=dados["cargo_atendente"],
        emoji=dados["emoji"],
        apresentacao=dados["apresentacao"],
        pergunta_menu=dados["pergunta_menu"],
        resposta_interesse=dados["resposta_interesse"],
        expediente=expediente_de_json(dados["expediente"]),
        interesses=tuple(
            Interesse(i["codigo"], i["rotulo"], tuple(i.get("palavras") or ())) for i in dados["interesses"]
        ),
        agendamento_online=bool(dados.get("agendamento_online")),
    )
