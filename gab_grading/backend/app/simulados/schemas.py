"""Os formatos do simulado na fronteira da API (o JSON que entra e que sai).

SimuladoCriar entra no POST, SimuladoAtualizar entra no PATCH (tudo opcional), e
SimuladoPublico sai nas respostas. O Field(min_length=3, ge=1...) e' a regra de
formato: o Pydantic recusa com 422 antes de a rota rodar.
"""
from datetime import date
from pydantic import BaseModel, ConfigDict, Field

class SimuladoCriar(BaseModel):
    identificacao: str = Field(min_length=3, description="Identificação única do simulado")
    data_aplicacao: date = Field(description="Data de aplicação do simulado")
    # usuario_id NÃO entra aqui (RN-05): o dono vem do token, no controller.
    ativo: bool = True
    # O número da primeira questão, como no caderno de prova (o ENEM Dia 2
    # começa na 91). Sem ele, começa em 1.
    primeira_questao: int = Field(1, ge=1, description="Número da primeira questão")
    # A divisão de área é opcional. Quem confere se o tipo e os dados fazem
    # sentido é o service (pelo divisao_para), e não o schema: assim só um
    # lugar do sistema sabe quais tipos de divisão existem.
    tipo_divisao: str | None = None
    dados_divisao: dict | None = None

class SimuladoPublico(BaseModel):
    # Sem esta linha, o Pydantic so aceita dicionario -- e como quem
    # está chegando é um objeto do SQLAlchemy (linha), vindo do repository é preciso converter
    model_config = ConfigDict(from_attributes=True)

    id: int
    identificacao: str
    data_aplicacao: date
    usuario_id: int
    ativo: bool
    primeira_questao: int
    tipo_divisao: str | None
    dados_divisao: dict | None

class SimuladoAtualizar(BaseModel):
    identificacao: str | None = Field(None, min_length=3)
    data_aplicacao: date | None = None
    ativo: bool | None = None
    primeira_questao: int | None = Field(None, ge=1)
    # Mandar os dois como null tira a divisão do simulado.
    tipo_divisao: str | None = None
    dados_divisao: dict | None = None