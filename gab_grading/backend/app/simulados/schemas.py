from datetime import date
from pydantic import BaseModel, ConfigDict, Field

class SimuladoCriar(BaseModel):
    identificacao: str = Field(min_length=3, description="Identificação única do simulado")
    data_aplicacao: date = Field(description="Data de aplicação do simulado")
    # usuario_id NÃO entra aqui (RN-05): o dono vem do token, no controller.
    ativo: bool = True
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
    tipo_divisao: str | None
    dados_divisao: dict | None

class SimuladoAtualizar(BaseModel):
    identificacao: str | None = Field(None, min_length=3)
    data_aplicacao: date | None = None
    ativo: bool | None = None
    # Mandar os dois como null tira a divisão do simulado.
    tipo_divisao: str | None = None
    dados_divisao: dict | None = None