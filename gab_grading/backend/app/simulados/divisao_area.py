# app/simulados/divisao_area.py
"""As divisoes de area por questao: o Strategy e o Factory Method juntos.

Cada simulado organiza suas questoes em areas de um jeito proprio. Alguns
usam faixas continuas e sequenciais (a questao 1 a 10 e Matematica). Outros
tem areas embaralhadas, sem seguir uma sequencia (a questao 3 e Quimica, a 4
e Historia, a 5 e Quimica de novo) -- nesse caso so' uma lista explicita,
questao a questao, resolve.

STRATEGY ("que regra vale?"): cada jeito vira uma classe, e todas respondem
a MESMA pergunta, area_da_questao. Quem usa (o service das questoes) nao
precisa saber qual delas esta' respondendo.

FACTORY METHOD ("como ela nasce?"): o tipo e os dados de cada divisao ficam
guardados no simulado, no banco, em JSON. Cada classe tem um `criar` que sabe
ler o SEU formato e montar a si mesma. Quem escolhe (divisao_para, no fim do
arquivo) so' escolhe a classe e pede a ela que se crie: nao sabe quais chaves
cada uma le.

A pergunta "qual tipo de divisao e' este?" existe no sistema inteiro uma vez
so': no dicionario DIVISOES, no fim deste arquivo.
"""
from ..questoes.models import Disciplina
from .erros import AreaNaoEncontrada, DivisaoInvalida, TipoDeDivisaoDesconhecido


def _componente(nome):
    # O JSON traz o componente como texto ("MATEMÁTICA"). Aqui ele vira o
    # enum Disciplina, o mesmo do campo da questao: assim a area da divisao e'
    # sempre um componente que existe, e nunca texto livre.
    try:
        return Disciplina(nome)
    except ValueError:
        raise DivisaoInvalida(f"Componente curricular desconhecido: {nome!r}") from None


class DivisaoDeArea:
    """O contrato: toda divisao sabe nascer e responde a mesma pergunta.

    O service so' conhece esta classe. As de baixo existem para ele sem nome.
    """

    @classmethod
    def criar(cls, dados):
        """Monta a divisao a partir dos dados guardados no simulado (o JSON)."""
        raise NotImplementedError

    def area_da_questao(self, numero_questao):
        """Devolve a area a que pertence a questao de numero dado."""
        raise NotImplementedError


class DivisaoPorFaixa(DivisaoDeArea):
    """Areas organizadas em intervalos continuos e sequenciais de questoes.

    Exemplo: Matematica de 136 a 180. Uma questao fora de todas as faixas nao
    tem area aqui: o componente dela e' escolhido na propria questao.
    """

    def __init__(self, faixas):
        # faixas: lista de tuplas (area, inicio, fim), os dois inclusivos
        self.faixas = faixas

    @classmethod
    def criar(cls, dados):
        # O formato da faixa: {"faixas": [{"componente", "inicio", "fim"}, ...]}
        faixas = []
        for faixa in dados["faixas"]:
            inicio, fim = int(faixa["inicio"]), int(faixa["fim"])
            if inicio > fim:
                raise DivisaoInvalida(f"A faixa de {inicio} a {fim} termina antes de começar")
            faixas.append((_componente(faixa["componente"]), inicio, fim))
        return cls(faixas)

    def area_da_questao(self, numero_questao):
        for area, inicio, fim in self.faixas:
            if inicio <= numero_questao <= fim:
                return area
        raise AreaNaoEncontrada(
            f"Questao {numero_questao} nao esta em nenhuma faixa cadastrada"
        )


class DivisaoPorListaExplicita(DivisaoDeArea):
    """Areas definidas questao a questao, sem depender de sequencia.

    Exemplo: dentro de Ciencias Humanas, a questao 3 e Geografia, a 4 e
    Historia, a 5 e Geografia de novo -- nao ha faixa que resolva isso.
    """

    def __init__(self, mapa):
        # mapa: dict {numero_questao: area}
        self.mapa = mapa

    @classmethod
    def criar(cls, dados):
        # O formato da lista: {"mapa": {"1": "GEOGRAFIA", "2": "SOCIOLOGIA"}}.
        # No JSON, a chave de um dicionario e' sempre texto: o "3" precisa
        # voltar a ser o numero 3, senao a pergunta pela questao 3 nunca acha.
        mapa = {int(numero): _componente(nome) for numero, nome in dados["mapa"].items()}
        return cls(mapa)

    def area_da_questao(self, numero_questao):
        if numero_questao not in self.mapa:
            raise AreaNaoEncontrada(
                f"Questao {numero_questao} nao tem area definida na lista"
            )
        return self.mapa[numero_questao]


# inclusão de nova divisão sem mexer no service.py
class DivisaoUnica(DivisaoDeArea):
    """Quando o simulado inteiro pertence a uma unica area, sem sub-divisao."""

    def __init__(self, area):
        self.area = area

    @classmethod
    def criar(cls, dados):
        # O formato da unica: {"componente": "MATEMÁTICA"}
        return cls(_componente(dados["componente"]))

    def area_da_questao(self, numero_questao):
        return self.area


# O unico lugar do sistema que sabe quais tipos de divisao existem.
# O dicionario guarda as CLASSES, sem parenteses: quem monta o objeto e' o
# criar de cada uma, com os dados daquele simulado.
DIVISOES = {
    "faixa": DivisaoPorFaixa,
    "lista_explicita": DivisaoPorListaExplicita,
    "unica": DivisaoUnica,
}


def divisao_para(tipo, dados):
    """Escolhe a classe do tipo pedido e pede a ela que se crie.

    Escolhe, mas nao sabe montar: as chaves de cada formato so' o criar de
    cada classe conhece.
    """
    if tipo not in DIVISOES:
        aceitos = ", ".join(DIVISOES)
        raise TipoDeDivisaoDesconhecido(
            f"Tipo de divisao desconhecido: {tipo!r} (aceitos: {aceitos})"
        )
    classe = DIVISOES[tipo]
    try:
        return classe.criar(dados)
    except (KeyError, TypeError, ValueError, AttributeError):
        # Faltou uma chave, ou veio texto onde era numero: o JSON nao esta' no
        # formato daquele tipo. Vira uma recusa clara, e nao um erro 500.
        raise DivisaoInvalida(
            f"Os dados da divisao {tipo!r} nao estao no formato esperado"
        ) from None
