"""As regras do GabGrading para Simulado, e mais nada.

Este arquivo decide. Nao levanta erro de protocolo, nao monta consulta e
nao abre conexao: quem fala HTTP e o controller, quem fala SQL e o
repository.
"""
from . import repository
from .divisao_area import divisao_para
from .erros import AreaNaoEncontrada, DivisaoInvalida, PrimeiraQuestaoTravada, SimuladoNaoEncontrado


def listar(db, usuario_id=None, identificacao=None, de=None, ate=None):
    # RN18: por padrao, so mostra os simulados ativos.
    # RN-08: e so os de quem pediu.
    # RN-14: a busca pela identificacao e o periodo sao opcionais. A busca so'
    # com espacos vale como busca vazia (a lista inteira). Uma busca que nao
    # acha nada nao e' erro: e' a lista vazia.
    identificacao = (identificacao or "").strip() or None
    return repository.listar(
        db, apenas_ativos=True, usuario_id=usuario_id,
        identificacao=identificacao, de=de, ate=ate,
    )


def buscar(db, simulado_id, usuario_id=None):
    # usuario_id=None: quem chama ja' confere o dono do jeito dele (como o
    # service das questoes); com o usuario_id, a conferencia e' feita aqui.
    simulado = repository.buscar(db, simulado_id)
    if simulado is None or not simulado.ativo:
        # RN18: um simulado inativo se comporta como se nao existisse.
        raise SimuladoNaoEncontrado(f"Simulado {simulado_id} nao encontrado")
    if usuario_id is not None and simulado.usuario_id != usuario_id:
        # RN-08: o de outra pessoa tambem se comporta como se nao existisse.
        raise SimuladoNaoEncontrado(f"Simulado {simulado_id} nao esta no seu acervo")
    return simulado


def _conferir_divisao(tipo, dados):
    # RN-25: a divisao de area e' opcional, mas se vier tem de fazer sentido.
    # Os dois campos andam juntos: ou o simulado tem tipo e dados, ou nao tem
    # nenhum dos dois.
    if tipo is None and dados is None:
        return
    if tipo is None or dados is None:
        raise DivisaoInvalida("Informe o tipo e os dados da divisao de area, ou nenhum dos dois")
    # Quem sabe se os dados estao no formato do tipo e' o criar de cada
    # divisao: se ela nao consegue nascer, o divisao_para recusa (422).
    divisao_para(tipo, dados)


def criar(db, dados):
    _conferir_divisao(dados.get("tipo_divisao"), dados.get("dados_divisao"))
    return repository.criar(db, dados)


def atualizar(db, simulado_id, mudancas, usuario_id=None):
    simulado = buscar(db, simulado_id, usuario_id)
    # RN-12: o numero da primeira questao so' muda enquanto o simulado nao tem
    # questoes; depois, os numeros ja' dados ficariam desencontrados.
    nova_primeira = mudancas.get("primeira_questao")
    if nova_primeira is not None and nova_primeira != simulado.primeira_questao and simulado.questoes:
        raise PrimeiraQuestaoTravada(
            "O simulado ja' tem questoes: o numero da primeira questao nao muda mais"
        )
    # Na edicao pode vir so' um dos dois campos: confere como o simulado vai
    # ficar, juntando o que mudou com o que ele ja' tinha.
    _conferir_divisao(
        mudancas.get("tipo_divisao", simulado.tipo_divisao),
        mudancas.get("dados_divisao", simulado.dados_divisao),
    )
    return repository.atualizar(db, simulado, mudancas)


def desativar(db, simulado_id, usuario_id=None):
    # RN09: apagar e' soft delete -- o registro nunca sai do banco.
    simulado = buscar(db, simulado_id, usuario_id)
    repository.desativar(db, simulado)

def componente_da_questao(simulado, numero_questao):
    """O componente curricular da questao de numero dado, pela divisao do simulado.

    E' aqui que o Strategy e' chamado: este service nao sabe se a divisao e'
    por faixa, por lista ou unica. Ele pede a divisao montada (divisao_para,
    o Factory Method) e faz a pergunta.
    """
    if simulado.tipo_divisao is None:
        raise AreaNaoEncontrada(
            f"O simulado {simulado.id} nao tem divisao de area: "
            f"informe o componente curricular da questao {numero_questao}"
        )
    divisao = divisao_para(simulado.tipo_divisao, simulado.dados_divisao)
    try:
        return divisao.area_da_questao(numero_questao)
    except AreaNaoEncontrada as erro:
        raise AreaNaoEncontrada(f"{erro}: informe o componente curricular dela") from None
