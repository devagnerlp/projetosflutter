from datetime import date

import pytest

from app.simulados import repository, service
from app.simulados.erros import ErroDeDivisao, SimuladoNaoEncontrado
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
