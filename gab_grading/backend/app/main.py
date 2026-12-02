"""O ponto de partida da API: o arquivo que o uvicorn sobe (app.main:app).

Aqui nada e' regra de negocio. O main.py so' monta a aplicacao:
1. cria o objeto `app` do FastAPI;
2. liga o CORS (quem pode chamar a API pelo navegador);
3. inclui os routers (os controllers de cada entidade, com as rotas);
4. registra os tradutores de recusa (o erro do service vira codigo HTTP).

O caminho de um pedido, de ponta a ponta: o app manda, por exemplo,
GET /simulados/ -> o FastAPI acha a rota no router do controller de simulados
-> o controller chama o service (a regra) -> o service chama o repository (o
SQL) -> a resposta volta pelo mesmo caminho. Se o service recusar (levantar um
erro), o tradutor registrado aqui transforma o erro em 404, 409 ou 422.
"""
import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from .alunos import controller as alunos_controller
from .alunos.erros import AlunoNaoEncontrado, ErroDeAluno
from .questoes import controller as questoes_controller
from .questoes.erros import ErroDeQuestao, QuestaoNaoEncontrada
from .respostas import controller as respostas_controller
from .respostas.erros import ErroDeResposta, RespostaInvalida

#from .database import Base, engine - saiu pq não usa mais o create_all.
from .simulados import controller as simulados_controller
from .simulados.erros import ErroDeDivisao, ErroDeSimulado, SimuladoNaoEncontrado
from .turma import controller as turma_controller
from .turma.erros import ErroDeTurma, TurmaNaoEncontrada
from .usuarios import controller as usuarios_controller
from .usuarios.erros import CredenciaisInvalidas, ErroDeUsuario
from fastapi.middleware.cors import CORSMiddleware

# No comeco do projeto, as tabelas eram criadas aqui, ao subir (create_all).
# Hoje quem cria e muda as tabelas e' o Alembic (as migracoes em alembic/):
# `poetry run alembic upgrade head`. Por isso a linha ficou comentada.
#Base.metadata.create_all(bind=engine)

# O objeto da aplicacao: e' nele que as rotas, o CORS e os tradutores se
# penduram. O title e a version aparecem no /docs.
app = FastAPI(title="API do GabGrading", version="0.3.0")
# O app Flutter roda no navegador, noutro endereco (a porta muda a cada
# `flutter run`). O navegador so' deixa uma pagina falar com outro endereco
# se a API disser que deixa: e' o CORS. Aqui: qualquer porta desta maquina e,
# na nuvem, o endereco publico do app, que vem da variavel ENDERECO_DO_APP (sem
# a barra no fim: o navegador manda o endereco sem ela, e a comparacao e' exata).
ENDERECO_DO_APP = os.getenv("ENDERECO_DO_APP", "").rstrip("/")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ENDERECO_DO_APP] if ENDERECO_DO_APP else [],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["*"],
    allow_headers=["*"],
)
# é um app por rota nova (entidade nova) que criamos, e o controller é quem sabe quais rotas existem. O app não sabe nada de simulados, só sabe que existe um controller que sabe.
# Cada include_router pendura no app todas as rotas de um router (o grupo de
# rotas de um controller). Entidade nova: um controller novo e uma linha aqui.
app.include_router(simulados_controller.router) #realiza guarda de rotas do controller de simulados - Padrão composite
app.include_router(questoes_controller.router)
app.include_router(turma_controller.router)
app.include_router(alunos_controller.router)
app.include_router(respostas_controller.router)
app.include_router(respostas_controller.router_por_turma)
app.include_router(usuarios_controller.router) #realiza guarda de rotas do controller de usuarios - Padrão composite

# Cada familia de erros (uma por entidade) tem UMA recusa que vira um codigo
# proprio: "nao achei" e' 404, e "isso nao faz sentido" e' 422. Qualquer outra
# recusa da familia e' um conflito (409). Entidade nova: uma linha aqui.
RECUSAS = {
    ErroDeSimulado: (SimuladoNaoEncontrado, 404),
    ErroDeQuestao: (QuestaoNaoEncontrada, 404),
    ErroDeTurma: (TurmaNaoEncontrada, 404),
    ErroDeAluno: (AlunoNaoEncontrado, 404),
    # 422: o corpo chegou, mas nao faz sentido para este simulado.
    ErroDeResposta: (RespostaInvalida, 422),
    # 422: toda recusa da divisao de area (tipo desconhecido, dados fora do
    # formato, questao sem area) e' um pedido que nao faz sentido.
    ErroDeDivisao: (ErroDeDivisao, 422),
}

def tradutor_de_recusa(recusa_especifica, codigo_da_especifica):
    """O unico lugar do sistema que transforma recusa em numero HTTP.

    Monta o tradutor de uma familia de erros: a recusa especifica vira o codigo
    dela, e as demais da familia viram 409.
    """
    # Uma funcao criada dentro de outra: cada chamada de tradutor_de_recusa
    # devolve um `traduzir` novo, que lembra a recusa e o codigo daquela
    # familia. O FastAPI chama o `traduzir` quando um erro da familia escapa
    # de uma rota, e o que ele devolve vira a resposta: o codigo e a frase.
    def traduzir(request: Request, erro: Exception):
        # isinstance: o erro e' a recusa especifica (ou filha dela)?
        codigo = codigo_da_especifica if isinstance(erro, recusa_especifica) else 409
        # A frase do erro (str(erro)) vai no "detail": e' a que o app mostra.
        return JSONResponse(status_code=codigo, content={"detail": str(erro)})
    return traduzir

# Registra um tradutor para cada familia da tabela. Por isso nenhum controller
# tem try/except: o erro sobe do service, passa pela rota e chega aqui.
for familia, (especifica, codigo) in RECUSAS.items():
    app.add_exception_handler(familia, tradutor_de_recusa(especifica, codigo))

# Os erros de usuario tem um caso a parte (o 401, com o cabecalho), por isso o
# tradutor deles e' escrito a mao. O @app.exception_handler(...) em cima da
# funcao faz o mesmo que o add_exception_handler do for acima.
@app.exception_handler(ErroDeUsuario)
def traduzir_recusa_de_usuario(request: Request, erro: ErroDeUsuario):
    if isinstance(erro, CredenciaisInvalidas):
        # 401 e' "nao sei quem voce e'". O cabecalho diz como se apresentar.
        return JSONResponse(
            status_code=401,
            content={"detail": str(erro)},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return JSONResponse(status_code=409, content={"detail": str(erro)})

# O main.py dos primeiros encontros, guardado como texto para comparar: as
# tres aspas fazem dele uma string solta, que o Python le e ignora. Nao roda.
"""
from fastapi import FastAPI

from .database import Base, engine
from .simulados import models  # importa para a tabela ser registrada na Base

# cria as tabelas ao subir. 
Base.metadata.create_all(bind=engine)

app = FastAPI(title="API do GabGrading", version="0.2.0")

@app.get("/")
def raiz():
    return {"status": "De pé", "mensagem": "API do GabGrading funcionando!"}
"""