"""As regras do GabGrading para Questao, e mais nada.

Este arquivo decide. Nao levanta erro de protocolo, nao monta consulta e
nao abre conexao: quem fala HTTP e o controller, quem fala SQL e o
repository.

Toda regra recebe o `usuario` -- quem esta' pedindo. A posse de Questao e'
indireta: ela pertence a um Simulado, que pertence a um usuario (RN11).
"""
from ..simulados import service as simulados_service
from ..simulados.erros import AreaNaoEncontrada
from . import repository
from .erros import QuestaoNaoEncontrada


def _simulado_do_usuario(db, usuario, simulado_id):
    # RN11: toda Questão precisa apontar para um simulado que exista e
    # pertence ao usuario logado -- mesma lógica de posse do Simulado.
    # simulados_service.buscar já recusa (404) simulado inexistente ou
    # inativo (RN18); aqui só falta conferir o dono.
    simulado = simulados_service.buscar(db, simulado_id)
    if simulado.usuario_id != usuario.id:
        raise QuestaoNaoEncontrada(
            f"Simulado {simulado_id} não está no seu acervo"
        )
    return simulado


def listar(db, usuario, simulado_id):
    _simulado_do_usuario(db, usuario, simulado_id)
    return repository.listar(db, simulado_id)


def buscar(db, usuario, simulado_id, questao_id):
    _simulado_do_usuario(db, usuario, simulado_id)
    questao = repository.buscar(db, questao_id)
    # RN13: a visibilidade e' herdada do simulado. Se a questao nao existe,
    # ou nao pertence a ESTE simulado, ela se comporta como se nao existisse.
    if questao is None or questao.simulado_id != simulado_id:
        raise QuestaoNaoEncontrada(f"Questao {questao_id} nao encontrada")
    return questao


def _proximo_numero(db, simulado):
    # RN-12: a primeira questao nasce com o numero da primeira questao do
    # simulado (o ENEM Dia 2 comeca na 91); as outras, com o maior ja' usado + 1.
    maior = repository.maior_numero(db, simulado.id)
    return simulado.primeira_questao if maior is None else maior + 1


def proxima(db, usuario, simulado_id):
    """O numero da proxima questao e o componente que ela herda (RN-25).

    O app pergunta isto antes de abrir o formulario da questao nova, para
    mostrar o componente ja' escolhido. Sem divisao que responda (sem divisao,
    ou fora das faixas), o componente vem None: o professor escolhe.
    """
    simulado = _simulado_do_usuario(db, usuario, simulado_id)
    numero = _proximo_numero(db, simulado)
    try:
        componente = simulados_service.componente_da_questao(simulado, numero)
    except AreaNaoEncontrada:
        componente = None
    return {"numero_questao": numero, "componente_curricular": componente}


def criar(db, usuario, simulado_id, dados):
    simulado = _simulado_do_usuario(db, usuario, simulado_id)
    numero = _proximo_numero(db, simulado)
    # RN-25: o componente escolhido na questao vale. Se nao veio, a questao
    # herda o componente pela divisao de area do simulado; se o simulado nao
    # sabe responder (sem divisao, ou a questao fora das faixas), recusa (422).
    if dados.get("componente_curricular") is None:
        componente = simulados_service.componente_da_questao(simulado, numero)
        dados = {**dados, "componente_curricular": componente}
    return repository.criar(db, {**dados, "simulado_id": simulado_id, "numero_questao": numero})


def atualizar(db, usuario, simulado_id, questao_id, mudancas):
    questao = buscar(db, usuario, simulado_id, questao_id)
    return repository.atualizar(db, questao, mudancas)