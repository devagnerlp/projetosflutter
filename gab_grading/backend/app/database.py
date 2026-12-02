"""A conexao com o banco: o motor, a fabrica de sessoes e o get_db.

So' tres arquivos do projeto sabem que existe um banco: este (como conectar),
os models (como sao as tabelas) e os repositories (as consultas). O service e o
controller recebem a sessao pronta e a repassam, sem saber qual banco e'.
"""
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Le o arquivo .env (na pasta backend/) e poe as variaveis dele no ambiente,
# como se tivessem sido definidas no terminal. Na nuvem (Render) nao ha .env:
# as variaveis vem do painel do servico.
load_dotenv()

# Sem valor padrao de proposito: faltando a variavel, a aplicacao nao
# sobe apontando para o banco errado - ela reclama na hora de subir.
URL = os.environ["DATABASE_URL"]

# O SQLite recusa ser usado de uma thread diferente da que abriu a
# conexao, e o FastAPI atende cada rota sincrona numa thread do pool.
# Esta e a UNICA linha do projeto que sabe qual banco esta' rodando -
# quando a URL vira postgresql://, ela some sozinha.
ARGS = {"check_same_thread": False} if URL.startswith("sqlite") else {}

# O engine (motor) e' a ligacao com o banco, criada uma vez so' quando a API
# sobe. O SessionLocal e' uma fabrica: cada SessionLocal() abre uma sessao nova,
# que e' a conversa com o banco durante um pedido. autoflush=False: nada vai ao
# banco sozinho no meio do caminho; vai no commit que o repository faz.
engine = create_engine(URL, connect_args=ARGS)
SessionLocal = sessionmaker(bind=engine, autoflush=False)

class Base(DeclarativeBase):
    """Todas as tabelas herdam daqui. E assim que o SQLAlchemy
    descobre quais existem.
    """

def get_db():
    """Uma sessao por requisicao, fechada mesmo se der erro.

    As rotas recebem a sessao com `db: Session = Depends(get_db)`: o FastAPI
    chama esta funcao antes da rota, e o que ela entrega no `yield` vira o `db`
    da rota. Quando a rota termina (deu certo ou deu erro), o FastAPI volta
    aqui e roda o `finally`, que fecha a sessao. O yield e' isso: entrega, espera
    a rota acabar e so' entao continua.

    Como a rota recebe a sessao de fora (injecao de dependencia), os testes
    trocam esta funcao por uma que entrega o banco de teste
    (app.dependency_overrides), sem mudar nenhuma rota.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
