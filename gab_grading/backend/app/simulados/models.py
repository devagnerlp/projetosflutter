from sqlalchemy import JSON, Boolean, Column, Date, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from ..database import Base

class Simulado(Base): # faz elo com Base do SQLAlchemy, que sabe quais tabelas existem
    """A TABELA que vira linha no banco.
    diferente de schema que atravessa a fronteira da API, 
    """

    # O nome da tabela no banco. Cada Column vira uma coluna; nullable=False e'
    # campo obrigatorio no banco, e o ForeignKey liga a coluna a outra tabela.
    __tablename__ = "simulados"

    id = Column(Integer, primary_key=True, index=True)
    identificacao = Column(String(120), nullable=False)
    data_aplicacao = Column(Date, nullable=False)
    usuario_id = Column(
        Integer, 
        ForeignKey("usuarios.id", name="fk_simulados_usuario")
    )
    ativo = Column(Boolean, nullable=False, default=True)
    # O numero da primeira questao, como no caderno de prova (RN-12): o ENEM
    # Dia 2 comeca na 91. As questoes seguintes vem em sequencia a partir dele.
    primeira_questao = Column(Integer, nullable=False, default=1, server_default="1")

    # Como as questoes deste simulado se dividem em areas (o Strategy de
    # divisao_area.py). As duas podem ficar vazias: simulado sem divisao
    # funciona como antes, e o componente e' escolhido em cada questao.
    # tipo_divisao: "faixa", "lista_explicita" ou "unica".
    tipo_divisao = Column(String(30), nullable=True)
    # dados_divisao: os dados daquele tipo, em JSON (as faixas, o mapa ou o
    # componente). Quem sabe ler cada formato e' o criar de cada divisao.
    dados_divisao = Column(JSON, nullable=True)

    # o dono: a ligacao que o SQLAlchemy monta em cima da coluna. simulado.usuario
    # e' o objeto Usuario inteiro, sem escrever consulta nenhuma.
    usuario = relationship("Usuario", back_populates="simulados")

    # o outro lado do relacionamento com Questao: um simulado, muitas
    # questoes. Nao cria coluna nenhuma -- a chave estrangeira mora em
    # questoes.simulado_id.
    questoes = relationship("Questao", back_populates="simulado")