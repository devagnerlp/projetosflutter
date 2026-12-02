class ErroDeSimulado(Exception):
    """Qualquer recusa sobre um simulado. Quem traduz para HTTP e' o tradutor
    registrado no main.py (a tabela RECUSAS): o nao encontrado vira 404, e as
    outras recusas da familia, 409."""

class SimuladoNaoEncontrado(ErroDeSimulado):
    """Pediram um simulado que nao existe, ou que esta inativo."""

class PrimeiraQuestaoTravada(ErroDeSimulado):
    """Tentaram mudar o numero da primeira questao de um simulado que ja' tem
    questoes: os numeros delas ficariam desencontrados (409)."""


class ErroDeDivisao(Exception):
    """Qualquer recusa sobre a divisao de area de um simulado.

    Todas viram 422 (a tabela RECUSAS, no main.py): o pedido chegou, mas a
    divisao nao faz sentido.
    """

class TipoDeDivisaoDesconhecido(ErroDeDivisao):
    """Levantada quando alguem pede uma divisao de area que nao existe."""

class DivisaoInvalida(ErroDeDivisao):
    """O tipo existe, mas os dados dele vieram fora do formato (falta uma
    chave, um componente que nao existe, uma faixa que termina antes de
    comecar)."""

class AreaNaoEncontrada(ErroDeDivisao):
    """Levantada quando uma questao nao cai em nenhuma faixa nem esta no mapa."""
