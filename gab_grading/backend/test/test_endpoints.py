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


def test_a_proxima_questao_mostra_o_numero_e_o_componente_herdado(cliente):
    ana = entrar(cliente, "ana@exemplo.com")
    simulado = criar_simulado(cliente, ana, {
        **ENEM, "primeira_questao": 136, "tipo_divisao": "faixa",
        "dados_divisao": {"faixas": [{"componente": "MATEMÁTICA", "inicio": 136, "fim": 136}]},
    })
    endereco = f"/simulados/{simulado['id']}/questoes/"

    antes = cliente.get(endereco + "proxima", headers=ana)
    cliente.post(endereco, json={"alternativa_correta": "A"}, headers=ana)
    depois = cliente.get(endereco + "proxima", headers=ana)

    assert antes.status_code == 200
    assert antes.json() == {"numero_questao": 136, "componente_curricular": "MATEMÁTICA"}
    assert depois.json() == {"numero_questao": 137, "componente_curricular": None}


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
    # Questao por questao: a 1 certa, a 2 errada (marcou C, a certa era B).
    assert [(q["numero_questao"], q["marcada"], q["acertou"]) for q in resultado.json()["questoes"]] == [
        (1, "A", True),
        (2, "C", False),
    ]


# --- a correcao por turma: as turmas corrigidas e o boletim ---------------------

def preparar_turmas(cliente, quem):
    """Um simulado de 2 questoes (A e B), a 3o A com Ana e Bruno, e a 3o B com Caio."""
    simulado = criar_simulado(cliente, quem)
    for letra in ["A", "B"]:
        cliente.post(
            f"/simulados/{simulado['id']}/questoes/",
            json={"alternativa_correta": letra, "componente_curricular": "MATEMÁTICA"},
            headers=quem,
        )
    alunos = {}
    for turma_nome, nomes in [("3º A", ["Ana", "Bruno"]), ("3º B", ["Caio"])]:
        turma = cliente.post("/turmas/", json={"nome": turma_nome}, headers=quem).json()
        alunos[turma_nome] = turma
        for nome in nomes:
            aluno = cliente.post(f"/turmas/{turma['id']}/alunos/", json={"nome": nome}, headers=quem).json()
            alunos[nome] = aluno
    return simulado, alunos


def lancar(cliente, quem, simulado, aluno, letras):
    respostas = [{"numero_questao": i + 1, "alternativa": letra} for i, letra in enumerate(letras)]
    cliente.put(
        f"/simulados/{simulado['id']}/alunos/{aluno['id']}/respostas",
        json={"respostas": respostas},
        headers=quem,
    )


def test_so_aparece_a_turma_que_tem_aluno_corrigido_neste_simulado(cliente):
    professor = entrar(cliente, "professor@exemplo.com")
    simulado, alunos = preparar_turmas(cliente, professor)
    lancar(cliente, professor, simulado, alunos["Ana"], ["A", "C"])

    resposta = cliente.get(f"/simulados/{simulado['id']}/turmas/", headers=professor)

    assert resposta.status_code == 200
    # a 3o B nao tem ninguem corrigido: nao aparece
    assert resposta.json() == [{"id": alunos["3º A"]["id"], "nome": "3º A", "corrigidos": 1, "total": 2}]


def test_respostas_de_outro_simulado_nao_contam(cliente):
    professor = entrar(cliente, "professor@exemplo.com")
    simulado, alunos = preparar_turmas(cliente, professor)
    outro = criar_simulado(cliente, professor, {"identificacao": "Outro simulado", "data_aplicacao": "2026-11-20"})
    cliente.post(
        f"/simulados/{outro['id']}/questoes/",
        json={"alternativa_correta": "A", "componente_curricular": "MATEMÁTICA"},
        headers=professor,
    )
    lancar(cliente, professor, outro, alunos["Ana"], ["A"])

    assert cliente.get(f"/simulados/{simulado['id']}/turmas/", headers=professor).json() == []


def test_o_boletim_da_a_nota_de_quem_respondeu_e_null_para_quem_nao(cliente):
    professor = entrar(cliente, "professor@exemplo.com")
    simulado, alunos = preparar_turmas(cliente, professor)
    lancar(cliente, professor, simulado, alunos["Ana"], ["A", "C"])

    resposta = cliente.get(
        f"/simulados/{simulado['id']}/turmas/{alunos['3º A']['id']}/boletim", headers=professor
    )

    assert resposta.status_code == 200
    ana, bruno = resposta.json()
    assert ana["nome"] == "Ana"
    assert ana["resultado"]["total_acertos"] == 1
    assert ana["resultado"]["nota"] == 5.0
    assert bruno == {"aluno_id": alunos["Bruno"]["id"], "nome": "Bruno", "resultado": None}


def test_o_boletim_e_as_turmas_corrigidas_de_outra_pessoa_dao_404(cliente):
    professor = entrar(cliente, "professor@exemplo.com")
    intrusa = entrar(cliente, "intrusa@exemplo.com")
    simulado, alunos = preparar_turmas(cliente, professor)

    turmas = cliente.get(f"/simulados/{simulado['id']}/turmas/", headers=intrusa)
    boletim = cliente.get(f"/simulados/{simulado['id']}/turmas/{alunos['3º A']['id']}/boletim", headers=intrusa)

    assert turmas.status_code == 404
    assert boletim.status_code == 404
