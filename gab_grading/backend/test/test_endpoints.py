"""Os testes de endpoint: a API inteira, pela porta da frente.

O TestClient faz os mesmos pedidos que o app faz (POST, GET, PATCH, DELETE,
com o token no cabecalho), sem uvicorn e sem navegador. O controller, o
service, o repository e o tradutor das recusas (main.py) rodam de verdade; so'
o banco e' o de teste, em memoria, que nasce vazio em cada teste.

Todo teste segue a mesma receita: prepara, faz o pedido e confere.
"""
import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app


@pytest.fixture
def cliente(db):
    # O Depends(get_db) das rotas e' uma peca que da' para trocar (injecao de
    # dependencia): aqui, cada rota recebe a sessao do banco de teste (a
    # fixture db, do conftest.py), e nao a do banco de verdade. Nenhuma rota
    # muda para isso.
    def sessao_de_teste():
        yield db

    app.dependency_overrides[get_db] = sessao_de_teste
    yield TestClient(app)
    # Depois do teste, a API volta a usar o banco de verdade.
    app.dependency_overrides.clear()


def entrar(cliente, email):
    """Cria a conta, faz o login e devolve o cabecalho com o token."""
    cliente.post("/usuarios/", json={"nome": "Teste", "email": email, "senha": "segredo123"})
    # O login e' um formulario (OAuth2): data=, e nao json=.
    resposta = cliente.post("/usuarios/login", data={"username": email, "password": "segredo123"})
    return {"Authorization": "Bearer " + resposta.json()["access_token"]}


ENEM = {"identificacao": "ENEM 2026 - Dia 2", "data_aplicacao": "2026-11-15"}


def criar_simulado(cliente, quem, corpo=ENEM):
    return cliente.post("/simulados/", json=corpo, headers=quem).json()


# --- autenticacao -------------------------------------------------------------

def test_sem_token_a_lista_de_simulados_devolve_401(cliente):
    assert cliente.get("/simulados/").status_code == 401


def test_senha_errada_devolve_401(cliente):
    entrar(cliente, "ana@exemplo.com")

    resposta = cliente.post("/usuarios/login", data={"username": "ana@exemplo.com", "password": "senha-errada"})

    assert resposta.status_code == 401


# --- o CRUD do simulado ---------------------------------------------------------

def test_criar_um_simulado_devolve_201_com_a_identificacao(cliente):
    ana = entrar(cliente, "ana@exemplo.com")

    resposta = cliente.post("/simulados/", json=ENEM, headers=ana)

    assert resposta.status_code == 201
    assert resposta.json()["identificacao"] == "ENEM 2026 - Dia 2"


def test_o_bruno_nao_ve_o_simulado_da_ana(cliente):
    ana = entrar(cliente, "ana@exemplo.com")
    bruno = entrar(cliente, "bruno@exemplo.com")
    simulado = criar_simulado(cliente, ana)

    lista_do_bruno = cliente.get("/simulados/", headers=bruno).json()
    detalhe = cliente.get(f"/simulados/{simulado['id']}", headers=bruno)

    assert lista_do_bruno == []
    assert detalhe.status_code == 404


def test_editar_muda_a_identificacao(cliente):
    ana = entrar(cliente, "ana@exemplo.com")
    simulado = criar_simulado(cliente, ana)

    resposta = cliente.patch(f"/simulados/{simulado['id']}", json={"identificacao": "ENEM 2026 - Dia 1"}, headers=ana)

    assert resposta.status_code == 200
    assert resposta.json()["identificacao"] == "ENEM 2026 - Dia 1"


def test_excluir_tira_o_simulado_da_lista(cliente):
    ana = entrar(cliente, "ana@exemplo.com")
    simulado = criar_simulado(cliente, ana)

    resposta = cliente.delete(f"/simulados/{simulado['id']}", headers=ana)

    assert resposta.status_code == 204
    assert cliente.get("/simulados/", headers=ana).json() == []


def test_simulado_que_nao_existe_devolve_404(cliente):
    ana = entrar(cliente, "ana@exemplo.com")

    assert cliente.get("/simulados/999", headers=ana).status_code == 404


def test_identificacao_curta_devolve_422(cliente):
    ana = entrar(cliente, "ana@exemplo.com")

    resposta = cliente.post("/simulados/", json={**ENEM, "identificacao": "AB"}, headers=ana)

    assert resposta.status_code == 422


# --- a busca (RN-14) ------------------------------------------------------------

def test_a_busca_devolve_so_o_que_combina(cliente):
    ana = entrar(cliente, "ana@exemplo.com")
    criar_simulado(cliente, ana)
    criar_simulado(cliente, ana, {"identificacao": "Simulado de Matemática", "data_aplicacao": "2026-11-20"})

    # o params= vira ?identificacao=enem no endereco, como o app faz
    resposta = cliente.get("/simulados/", params={"identificacao": "enem"}, headers=ana)

    assert resposta.status_code == 200
    assert [s["identificacao"] for s in resposta.json()] == ["ENEM 2026 - Dia 2"]


# --- a divisao de area e a heranca do componente (RN-25) ------------------------

def test_divisao_que_nao_faz_sentido_devolve_422(cliente):
    ana = entrar(cliente, "ana@exemplo.com")

    resposta = cliente.post(
        "/simulados/",
        json={**ENEM, "tipo_divisao": "unica", "dados_divisao": {"componente": "ASTROLOGIA"}},
        headers=ana,
    )

    assert resposta.status_code == 422


def test_a_questao_sem_componente_herda_o_da_faixa_e_fora_dela_e_recusada(cliente):
    ana = entrar(cliente, "ana@exemplo.com")
    simulado = criar_simulado(cliente, ana, {
        **ENEM, "primeira_questao": 136, "tipo_divisao": "faixa",
        "dados_divisao": {"faixas": [{"componente": "MATEMÁTICA", "inicio": 136, "fim": 136}]},
    })
    endereco = f"/simulados/{simulado['id']}/questoes/"

    dentro = cliente.post(endereco, json={"alternativa_correta": "A"}, headers=ana)
    fora = cliente.post(endereco, json={"alternativa_correta": "B"}, headers=ana)

    assert dentro.status_code == 201
    assert dentro.json()["numero_questao"] == 136
    assert dentro.json()["componente_curricular"] == "MATEMÁTICA"
    assert fora.status_code == 422


# --- a correcao, pela fachada ---------------------------------------------------

def test_lancar_as_respostas_e_corrigir(cliente):
    ana = entrar(cliente, "ana@exemplo.com")
    simulado = criar_simulado(cliente, ana)
    for letra in ["A", "B"]:
        cliente.post(
            f"/simulados/{simulado['id']}/questoes/",
            json={"alternativa_correta": letra, "componente_curricular": "MATEMÁTICA"},
            headers=ana,
        )
    turma = cliente.post("/turmas/", json={"nome": "3º A"}, headers=ana).json()
    aluno = cliente.post(f"/turmas/{turma['id']}/alunos/", json={"nome": "Bruno"}, headers=ana).json()
    base = f"/simulados/{simulado['id']}/alunos/{aluno['id']}"

    lancou = cliente.put(base + "/respostas", json={"respostas": [
        {"numero_questao": 1, "alternativa": "A"},
        {"numero_questao": 2, "alternativa": "C"},
    ]}, headers=ana)
    resultado = cliente.get(base + "/resultado", headers=ana)

    assert lancou.status_code == 200
    assert resultado.status_code == 200
    assert resultado.json()["total_acertos"] == 1
    assert resultado.json()["nota"] == 5.0
