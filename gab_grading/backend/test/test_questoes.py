from datetime import date

import pytest

from app.questoes import service
from app.questoes.erros import QuestaoNaoEncontrada
from app.questoes.models import AlternativaCorreta, Disciplina
from app.simulados import service as simulados_service
from app.simulados.erros import AreaNaoEncontrada, SimuladoNaoEncontrado
from app.usuarios import service as usuarios_service


def criar_usuario(db, email):
    return usuarios_service.cadastrar(db, {"nome": "Fulano", "email": email, "senha": "segredo123"})


def criar_simulado(db, dono):
    return simulados_service.criar(
        db, {"identificacao": "Simulado A", "data_aplicacao": date(2026, 10, 1), "usuario_id": dono.id}
    )


def dados_da_questao(alternativa=AlternativaCorreta.A):
    return {"alternativa_correta": alternativa, "componente_curricular": Disciplina.MATEMATICA, "conteudo": None}


def test_a_numeracao_e_sequencial_dentro_do_simulado(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = criar_simulado(db, ana)

    q1 = service.criar(db, ana, simulado.id, dados_da_questao())
    q2 = service.criar(db, ana, simulado.id, dados_da_questao())
    q3 = service.criar(db, ana, simulado.id, dados_da_questao())

    assert [q1.numero_questao, q2.numero_questao, q3.numero_questao] == [1, 2, 3]


def test_cada_simulado_comeca_a_numeracao_do_um(db):
    ana = criar_usuario(db, "ana@x.com")
    primeiro = criar_simulado(db, ana)
    segundo = criar_simulado(db, ana)
    service.criar(db, ana, primeiro.id, dados_da_questao())
    service.criar(db, ana, primeiro.id, dados_da_questao())

    questao = service.criar(db, ana, segundo.id, dados_da_questao())

    assert questao.numero_questao == 1


def test_nao_cria_questao_no_simulado_de_outra_pessoa(db):
    ana = criar_usuario(db, "ana@x.com")
    bia = criar_usuario(db, "bia@x.com")
    simulado = criar_simulado(db, ana)

    with pytest.raises(QuestaoNaoEncontrada):
        service.criar(db, bia, simulado.id, dados_da_questao())

    assert service.listar(db, ana, simulado.id) == []


def test_nao_cria_questao_em_simulado_que_nao_existe(db):
    ana = criar_usuario(db, "ana@x.com")

    with pytest.raises(SimuladoNaoEncontrado):
        service.criar(db, ana, 999, dados_da_questao())


def test_listar_devolve_as_questoes_em_ordem_de_numero(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = criar_simulado(db, ana)
    for _ in range(3):
        service.criar(db, ana, simulado.id, dados_da_questao())

    questoes = service.listar(db, ana, simulado.id)

    assert [q.numero_questao for q in questoes] == [1, 2, 3]


def test_questoes_somem_quando_o_simulado_e_desativado(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = criar_simulado(db, ana)
    questao = service.criar(db, ana, simulado.id, dados_da_questao())

    simulados_service.desativar(db, simulado.id, ana.id)

    with pytest.raises(SimuladoNaoEncontrado):
        service.listar(db, ana, simulado.id)
    with pytest.raises(SimuladoNaoEncontrado):
        service.buscar(db, ana, simulado.id, questao.id)


def test_buscar_questao_por_um_simulado_que_nao_e_o_dela(db):
    ana = criar_usuario(db, "ana@x.com")
    primeiro = criar_simulado(db, ana)
    segundo = criar_simulado(db, ana)
    questao = service.criar(db, ana, primeiro.id, dados_da_questao())

    with pytest.raises(QuestaoNaoEncontrada):
        service.buscar(db, ana, segundo.id, questao.id)


def test_atualizar_muda_a_alternativa_e_mantem_o_numero(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = criar_simulado(db, ana)
    questao = service.criar(db, ana, simulado.id, dados_da_questao(AlternativaCorreta.A))

    atualizada = service.atualizar(
        db, ana, simulado.id, questao.id, {"alternativa_correta": AlternativaCorreta.C}
    )

    assert atualizada.alternativa_correta == AlternativaCorreta.C
    assert atualizada.numero_questao == 1

# --- RN-25: a questao herda o componente pela divisao do simulado -----------

def simulado_com_faixa(db, dono):
    # Matematica nas questoes 1 e 2; a 3 fica fora de qualquer faixa, como o
    # bloco embaralhado de Ciencias da Natureza no ENEM.
    return simulados_service.criar(db, {
        "identificacao": "ENEM", "data_aplicacao": date(2026, 11, 8), "usuario_id": dono.id,
        "tipo_divisao": "faixa",
        "dados_divisao": {"faixas": [{"componente": "MATEMÁTICA", "inicio": 1, "fim": 2}]},
    })


def sem_componente():
    return {"alternativa_correta": AlternativaCorreta.A, "componente_curricular": None, "conteudo": None}


def test_questao_sem_componente_herda_o_da_faixa(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = simulado_com_faixa(db, ana)

    q1 = service.criar(db, ana, simulado.id, sem_componente())
    q2 = service.criar(db, ana, simulado.id, sem_componente())

    assert [q1.componente_curricular, q2.componente_curricular] == [Disciplina.MATEMATICA] * 2


def test_componente_escolhido_na_questao_vale_mais_que_a_divisao(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = simulado_com_faixa(db, ana)

    questao = service.criar(db, ana, simulado.id, {**sem_componente(), "componente_curricular": Disciplina.FISICA})

    assert questao.componente_curricular == Disciplina.FISICA


def test_questao_fora_das_faixas_sem_componente_e_recusada(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = simulado_com_faixa(db, ana)
    service.criar(db, ana, simulado.id, sem_componente())   # 1
    service.criar(db, ana, simulado.id, sem_componente())   # 2, a ultima da faixa

    # a 3 esta' logo depois do fim da faixa: o limite
    with pytest.raises(AreaNaoEncontrada):
        service.criar(db, ana, simulado.id, sem_componente())
    # com o componente escolhido, a mesma questao entra
    terceira = service.criar(db, ana, simulado.id, {**sem_componente(), "componente_curricular": Disciplina.QUIMICA})
    assert terceira.numero_questao == 3


def test_simulado_sem_divisao_exige_o_componente(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = criar_simulado(db, ana)

    with pytest.raises(AreaNaoEncontrada):
        service.criar(db, ana, simulado.id, sem_componente())


# --- a proxima questao: o que o formulario mostra antes de salvar ------------

def test_a_proxima_questao_traz_o_componente_da_faixa(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = simulado_com_faixa(db, ana)
    service.criar(db, ana, simulado.id, sem_componente())   # 1

    # a 2 e' a ultima da faixa: o limite, ainda dentro
    assert service.proxima(db, ana, simulado.id) == {
        "numero_questao": 2, "componente_curricular": Disciplina.MATEMATICA,
    }


def test_a_proxima_questao_fora_das_faixas_vem_sem_componente(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = simulado_com_faixa(db, ana)
    service.criar(db, ana, simulado.id, sem_componente())   # 1
    service.criar(db, ana, simulado.id, sem_componente())   # 2

    # a 3 e' a primeira depois do fim da faixa: o professor escolhe
    assert service.proxima(db, ana, simulado.id) == {
        "numero_questao": 3, "componente_curricular": None,
    }


def test_a_proxima_questao_da_area_unica(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = simulados_service.criar(db, {
        "identificacao": "Recuperacao", "data_aplicacao": date(2026, 12, 1), "usuario_id": ana.id,
        "tipo_divisao": "unica", "dados_divisao": {"componente": "FÍSICA"},
    })

    assert service.proxima(db, ana, simulado.id) == {
        "numero_questao": 1, "componente_curricular": Disciplina.FISICA,
    }


def test_a_proxima_questao_sem_divisao_vem_sem_componente(db):
    ana = criar_usuario(db, "ana@x.com")
    simulado = criar_simulado(db, ana)

    assert service.proxima(db, ana, simulado.id) == {
        "numero_questao": 1, "componente_curricular": None,
    }


def test_a_proxima_questao_do_simulado_de_outra_pessoa_e_recusada(db):
    ana = criar_usuario(db, "ana@x.com")
    bia = criar_usuario(db, "bia@x.com")
    simulado = criar_simulado(db, ana)

    with pytest.raises(QuestaoNaoEncontrada):
        service.proxima(db, bia, simulado.id)


# --- RN-12: a numeracao comeca no numero da primeira questao do simulado ----

def test_a_numeracao_comeca_na_primeira_questao_do_simulado(db):
    ana = criar_usuario(db, "ana@x.com")
    # o ENEM Dia 2 comeca na questao 91
    simulado = simulados_service.criar(db, {
        "identificacao": "ENEM Dia 2", "data_aplicacao": date(2026, 11, 15),
        "usuario_id": ana.id, "primeira_questao": 91,
    })

    q1 = service.criar(db, ana, simulado.id, dados_da_questao())
    q2 = service.criar(db, ana, simulado.id, dados_da_questao())

    assert [q1.numero_questao, q2.numero_questao] == [91, 92]


def test_a_faixa_usa_os_numeros_do_caderno_de_prova(db):
    ana = criar_usuario(db, "ana@x.com")
    # Matematica de 136 a 180, num simulado que comeca na 136
    simulado = simulados_service.criar(db, {
        "identificacao": "ENEM Dia 2", "data_aplicacao": date(2026, 11, 15),
        "usuario_id": ana.id, "primeira_questao": 136,
        "tipo_divisao": "faixa",
        "dados_divisao": {"faixas": [{"componente": "MATEMÁTICA", "inicio": 136, "fim": 180}]},
    })

    questao = service.criar(db, ana, simulado.id, sem_componente())

    assert questao.numero_questao == 136
    assert questao.componente_curricular == Disciplina.MATEMATICA
