from datetime import date

import pytest
from pydantic import ValidationError

from app.simulados import repository, service
from app.questoes import service as questoes_service
from app.simulados.erros import ErroDeDivisao, PrimeiraQuestaoTravada, SimuladoNaoEncontrado
from app.simulados.schemas import SimuladoCriar
from app.usuarios import service as usuarios_service


def criar_usuario(db, email):
    return usuarios_service.cadastrar(db, {"nome": "Fulano", "email": email, "senha": "segredo123"})


def criar_simulado(db, dono, identificacao="Simulado A"):
    return service.criar(
        db,
        {"identificacao": identificacao, "data_aplicacao": date(2026, 10, 1), "usuario_id": dono.id},
    )


def test_listar_mostra_so_os_simulados_do_dono(db):
    ana = criar_usuario(db, "ana@x.com")
    bia = criar_usuario(db, "bia@x.com")
    criar_simulado(db, ana, "Simulado da Ana")
    criar_simulado(db, bia, "Simulado da Bia")

    da_ana = service.listar(db, ana.id)

    assert [s.identificacao for s in da_ana] == ["Simulado da Ana"]


def test_buscar_o_simulado_de_outra_pessoa_se_comporta_como_inexistente(db):
    ana = criar_usuario(db, "ana@x.com")
    bia = criar_usuario(db, "bia@x.com")
    simulado = criar_simulado(db, ana)

    with pytest.raises(SimuladoNaoEncontrado):
        service.buscar(db, simulado.id, bia.id)


def test_buscar_simulado_que_nao_existe(db):
    ana = criar_usuario(db, "ana@x.com")

    with pytest.raises(SimuladoNaoEncontrado):
        service.buscar(db, 999, ana.id)


def test_desativar_e_soft_delete_o_registro_continua_no_banco(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = criar_simulado(db, ana)

    service.desativar(db, simulado.id, ana.id)

    assert repository.buscar(db, simulado.id).ativo is False
    assert service.listar(db, ana.id) == []
    with pytest.raises(SimuladoNaoEncontrado):
        service.buscar(db, simulado.id, ana.id)


def test_atualizar_muda_a_identificacao_do_proprio_simulado(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = criar_simulado(db, ana)

    atualizado = service.atualizar(db, simulado.id, {"identificacao": "Novo nome"}, ana.id)

    assert atualizado.identificacao == "Novo nome"


def test_atualizar_o_simulado_de_outra_pessoa_e_recusado(db):
    ana = criar_usuario(db, "ana@x.com")
    bia = criar_usuario(db, "bia@x.com")
    simulado = criar_simulado(db, ana)

    with pytest.raises(SimuladoNaoEncontrado):
        service.atualizar(db, simulado.id, {"identificacao": "Invadido"}, bia.id)

    assert repository.buscar(db, simulado.id).identificacao == "Simulado A"


def test_o_corpo_do_cadastro_nao_pede_nem_guarda_o_dono():
    # RN-05: o usuario_id vem do token, nunca do corpo da requisicao
    corpo = SimuladoCriar(identificacao="Simulado A", data_aplicacao="2026-10-01", usuario_id=999)

    assert "usuario_id" not in SimuladoCriar.model_fields
    assert "usuario_id" not in corpo.model_dump()


# --- RN-25: a divisao de area e' conferida ao salvar o simulado -------------

def com_divisao(dono, tipo, dados):
    return {"identificacao": "ENEM", "data_aplicacao": date(2026, 11, 8), "usuario_id": dono.id,
            "tipo_divisao": tipo, "dados_divisao": dados}


def test_simulado_guarda_a_divisao_de_area(db):
    ana = criar_usuario(db, "ana@x.com")

    simulado = service.criar(db, com_divisao(ana, "unica", {"componente": "MATEMÁTICA"}))

    assert simulado.tipo_divisao == "unica"
    assert simulado.dados_divisao == {"componente": "MATEMÁTICA"}


@pytest.mark.parametrize(
    "tipo, dados",
    [
        ("inventado", {"componente": "MATEMÁTICA"}),   # tipo que nao existe
        ("unica", {"componente": "ASTROLOGIA"}),       # componente que nao existe
        ("faixa", None),                               # tipo sem os dados
        (None, {"componente": "MATEMÁTICA"}),          # dados sem o tipo
    ],
)
def test_simulado_com_divisao_que_nao_faz_sentido_e_recusado(db, tipo, dados):
    ana = criar_usuario(db, "ana@x.com")

    with pytest.raises(ErroDeDivisao):
        service.criar(db, com_divisao(ana, tipo, dados))
    assert service.listar(db, ana.id) == []


def test_editar_so_os_dados_confere_com_o_tipo_que_ja_estava(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = service.criar(db, com_divisao(ana, "unica", {"componente": "MATEMÁTICA"}))

    # o tipo continua "unica", e o mapa nao e' formato de "unica"
    with pytest.raises(ErroDeDivisao):
        service.atualizar(db, simulado.id, {"dados_divisao": {"mapa": {"1": "GEOGRAFIA"}}}, ana.id)


def test_editar_com_os_dois_nulos_tira_a_divisao(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = service.criar(db, com_divisao(ana, "unica", {"componente": "MATEMÁTICA"}))

    editado = service.atualizar(db, simulado.id, {"tipo_divisao": None, "dados_divisao": None}, ana.id)

    assert editado.tipo_divisao is None and editado.dados_divisao is None


# --- RN-12: o numero da primeira questao ------------------------------------

@pytest.mark.parametrize("primeira, aceita", [(1, True), (0, False)])
def test_a_primeira_questao_comeca_em_1_ou_mais(primeira, aceita):
    dados = {"identificacao": "ENEM", "data_aplicacao": "2026-11-15", "primeira_questao": primeira}
    if aceita:
        assert SimuladoCriar(**dados).primeira_questao == primeira
    else:
        with pytest.raises(ValidationError):
            SimuladoCriar(**dados)


def test_sem_questoes_a_primeira_questao_pode_mudar(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = criar_simulado(db, ana)

    editado = service.atualizar(db, simulado.id, {"primeira_questao": 91}, ana.id)

    assert editado.primeira_questao == 91


def test_com_questoes_a_primeira_questao_nao_muda_mais(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = criar_simulado(db, ana)
    questoes_service.criar(
        db, ana, simulado.id,
        {"alternativa_correta": "A", "componente_curricular": "MATEMÁTICA", "conteudo": None},
    )

    with pytest.raises(PrimeiraQuestaoTravada):
        service.atualizar(db, simulado.id, {"primeira_questao": 91}, ana.id)
    # mandar o mesmo numero de antes nao e' mudanca: passa
    service.atualizar(db, simulado.id, {"primeira_questao": 1}, ana.id)


# --- RN-14: a busca pela identificacao e o periodo ---------------------------

def criar_com_data(db, dono, identificacao, data):
    return service.criar(db, {"identificacao": identificacao, "data_aplicacao": data, "usuario_id": dono.id})


def test_a_busca_acha_um_pedaco_da_identificacao_sem_ligar_para_maiuscula(db):
    ana = criar_usuario(db, "ana@x.com")
    criar_com_data(db, ana, "ENEM 2026 - Dia 1", date(2026, 11, 8))
    criar_com_data(db, ana, "Simulado de Matemática", date(2026, 11, 20))

    achados = service.listar(db, ana.id, identificacao="enem")

    assert [s.identificacao for s in achados] == ["ENEM 2026 - Dia 1"]


def test_a_busca_que_nao_acha_devolve_a_lista_vazia(db):
    ana = criar_usuario(db, "ana@x.com")
    criar_com_data(db, ana, "ENEM 2026 - Dia 1", date(2026, 11, 8))

    assert service.listar(db, ana.id, identificacao="xyz") == []


def test_a_busca_vazia_e_a_lista_inteira(db):
    ana = criar_usuario(db, "ana@x.com")
    criar_com_data(db, ana, "ENEM 2026 - Dia 1", date(2026, 11, 8))
    criar_com_data(db, ana, "Simulado de Matemática", date(2026, 11, 20))

    assert len(service.listar(db, ana.id, identificacao="   ")) == 2


def test_a_busca_nunca_mostra_o_simulado_de_outra_pessoa(db):
    ana = criar_usuario(db, "ana@x.com")
    bia = criar_usuario(db, "bia@x.com")
    criar_com_data(db, bia, "ENEM da Bia", date(2026, 11, 8))

    assert service.listar(db, ana.id, identificacao="enem") == []


@pytest.mark.parametrize(
    "de, ate, esperados",
    [
        (date(2026, 11, 8), None, ["Dia 1", "Dia 2"]),     # de: o proprio dia entra
        (date(2026, 11, 9), None, ["Dia 2"]),              # um dia depois, ja' nao
        (None, date(2026, 11, 15), ["Dia 1", "Dia 2"]),    # ate: o proprio dia entra
        (None, date(2026, 11, 14), ["Dia 1"]),             # um dia antes, ja' nao
        (date(2026, 11, 20), date(2026, 11, 1), []),       # periodo ao contrario: nada
    ],
)
def test_o_periodo_inclui_os_dois_limites(db, de, ate, esperados):
    ana = criar_usuario(db, "ana@x.com")
    criar_com_data(db, ana, "Dia 1", date(2026, 11, 8))
    criar_com_data(db, ana, "Dia 2", date(2026, 11, 15))

    achados = service.listar(db, ana.id, de=de, ate=ate)

    assert [s.identificacao for s in achados] == esperados
