from sqlalchemy import Column, Integer, String, Boolean
from sqlalchemy.orm import relationship
from ..database import Base

class Usuario(Base):
    """A TABELA que vira linha no banco: a conta de quem usa o sistema.

    A senha nao e' guardada: so' o hash dela (senha_hash). O unique=True do
    e-mail faz o proprio banco recusar duas contas com o mesmo e-mail, e o
    index=True deixa rapida a busca por e-mail que o login faz.
    """

    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(80), nullable=False)
    email = Column(String(120), nullable=False, unique=True, index=True)
    senha_hash = Column(String(100), nullable=False)
    ativo = Column(Boolean, nullable=False, default=True)


    # o outro lado do relacionamento: um usuario, muitos simulados. Nao cria
    # coluna nenhuma -- a chave estrangeira mora em simulados.usuario_id.
    simulados = relationship("Simulado", back_populates="usuario")