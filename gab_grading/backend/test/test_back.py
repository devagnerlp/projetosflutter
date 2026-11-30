import pytest

from app.simulados.divisao_area import (
    DivisaoPorFaixa,
    DivisaoPorListaExplicita,
    DivisaoUnica,
    divisao_para,
)
from app.questoes.models import Disciplina
from app.simulados.erros import AreaNaoEncontrada, DivisaoInvalida, TipoDeDivisaoDesconhecido

def test_faixa_devolve_a_area_da_questao():
    # preparar: Matemática vai de 1 a 10, Ciências de 11 a 20
    divisao = DivisaoPorFaixa([("Matemática", 1, 10), ("Ciências", 11, 20)])

    # executar e conferir
    assert divisao.area_da_questao(5) == "Matemática"
    assert divisao.area_da_questao(15) == "Ciências"

@pytest.mark.parametrize(
    "questao, area_esperada",
    [(1, "Matemática"), (10, "Matemática"), (11, "Ciências"), (20, "Ciências")],
)
def test_faixa_nos_limites_parametrizado(questao, area_esperada):
    divisao = DivisaoPorFaixa([("Matemática", 1, 10), ("Ciências", 11, 20)])

    assert divisao.area_da_questao(questao) == area_esperada

def test_faixa_nos_limites():
    # preparar: Matemática vai de 1 a 10, Ciências de 11 a 20
    divisao = DivisaoPorFaixa([("Matemática", 1, 10), ("Ciências", 11, 20)])

    # executar e conferir
    assert divisao.area_da_questao(1) == "Matemática"   # primeira da faixa
    assert divisao.area_da_questao(10) == "Matemática"  # última da faixa
    assert divisao.area_da_questao(11) == "Ciências"    # primeira da seguinte
    assert divisao.area_da_questao(20) == "Ciências"    # última da seguinte
    
@pytest.mark.parametrize("questao", [0, 21])
def test_faixa_recusa_questao_fora_de_qualquer_faixa(questao):
    divisao = DivisaoPorFaixa([("Matemática", 1, 10), ("Ciências", 11, 20)])

    with pytest.raises(AreaNaoEncontrada):
        divisao.area_da_questao(questao)

def test_lista_explicita_devolve_a_area_de_cada_questao():
    # áreas embaralhadas: não existe faixa que resolva isso
    divisao = DivisaoPorListaExplicita({1: "Geografia", 2: "Sociologia", 3: "Geografia"})

    assert divisao.area_da_questao(1) == "Geografia"
    assert divisao.area_da_questao(2) == "Sociologia"
    assert divisao.area_da_questao(3) == "Geografia"


def test_lista_explicita_recusa_questao_que_nao_esta_no_mapa():
    divisao = DivisaoPorListaExplicita({1: "Geografia"})

    with pytest.raises(AreaNaoEncontrada):
        divisao.area_da_questao(2)


def test_unica_devolve_sempre_a_mesma_area():
    divisao = DivisaoUnica("Matemática")

    assert divisao.area_da_questao(1) == "Matemática"
    assert divisao.area_da_questao(999) == "Matemática"

def test_fabrica_monta_a_divisao_do_tipo_pedido():
    # os dados chegam como estao guardados no simulado: em JSON
    assert isinstance(
        divisao_para("faixa", {"faixas": [{"componente": "MATEMÁTICA", "inicio": 1, "fim": 10}]}),
        DivisaoPorFaixa,
    )
    assert isinstance(divisao_para("lista_explicita", {"mapa": {"1": "GEOGRAFIA"}}), DivisaoPorListaExplicita)
    assert isinstance(divisao_para("unica", {"componente": "MATEMÁTICA"}), DivisaoUnica)


def test_fabrica_recusa_tipo_desconhecido():
    with pytest.raises(TipoDeDivisaoDesconhecido):
        divisao_para("inventado", None)


# --- O Factory Method: cada divisao sabe ler o seu formato -------------------

def test_faixa_criada_do_json_responde_com_o_componente():
    divisao = DivisaoPorFaixa.criar({"faixas": [{"componente": "MATEMÁTICA", "inicio": 136, "fim": 180}]})

    assert divisao.area_da_questao(136) == Disciplina.MATEMATICA
    assert divisao.area_da_questao(180) == Disciplina.MATEMATICA


def test_lista_criada_do_json_converte_a_chave_de_texto_em_numero():
    # no JSON a chave "3" e' texto; a pergunta e' pela questao 3, um numero
    divisao = DivisaoPorListaExplicita.criar({"mapa": {"3": "QUÍMICA", "4": "FÍSICA"}})

    assert divisao.area_da_questao(3) == Disciplina.QUIMICA
    assert divisao.area_da_questao(4) == Disciplina.FISICA


def test_unica_criada_do_json():
    assert DivisaoUnica.criar({"componente": "BIOLOGIA"}).area_da_questao(7) == Disciplina.BIOLOGIA


def test_componente_que_nao_existe_e_recusado():
    with pytest.raises(DivisaoInvalida):
        divisao_para("unica", {"componente": "ASTROLOGIA"})


@pytest.mark.parametrize("inicio, fim, aceita", [(10, 10, True), (11, 10, False)])
def test_faixa_nos_limites_do_inicio_e_do_fim(inicio, fim, aceita):
    # uma faixa de uma questao so' (10 a 10) vale; uma que termina antes de
    # comecar (11 a 10) nao
    dados = {"faixas": [{"componente": "MATEMÁTICA", "inicio": inicio, "fim": fim}]}
    if aceita:
        assert divisao_para("faixa", dados).area_da_questao(10) == Disciplina.MATEMATICA
    else:
        with pytest.raises(DivisaoInvalida):
            divisao_para("faixa", dados)


@pytest.mark.parametrize(
    "tipo, dados",
    [
        ("faixa", {"mapa": {"1": "GEOGRAFIA"}}),          # a chave de outro tipo
        ("faixa", {"faixas": [{"componente": "MATEMÁTICA", "inicio": "um", "fim": 10}]}),
        ("lista_explicita", {"mapa": {"primeira": "GEOGRAFIA"}}),
        ("unica", None),
    ],
)
def test_dados_fora_do_formato_viram_recusa_e_nao_erro_500(tipo, dados):
    with pytest.raises(DivisaoInvalida):
        divisao_para(tipo, dados)
