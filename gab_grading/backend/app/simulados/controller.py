"""As rotas de /simulados: a porta de entrada HTTP do simulado.

O controller recebe o pedido, pega quem esta' logado e chama o service. Ele nao
decide nada: a regra mora no service, e o SQL, no repository.
"""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from . import service
from ..seguranca import get_current_user
from ..usuarios.models import Usuario
from .schemas import SimuladoAtualizar, SimuladoCriar, SimuladoPublico

# O grupo de rotas do simulado. O prefix vai na frente de todas elas, as tags
# agrupam no /docs, e o dependencies poe o porteiro (get_current_user) em todas:
# sem token valido, nenhuma rota daqui roda (401).
router = APIRouter(prefix="/simulados", tags=["Simulados"], 
                   dependencies=[Depends(get_current_user)])

# Nenhum `if` de regra e nenhum `try` aqui: as recusas do Service viram
# HTTP no tradutor registrado no main.py, uma vez para todas as rotas.
#
# O response_model diz o formato da resposta: o FastAPI converte o que a rota
# devolve (o objeto do banco) no schema, e so' os campos dele saem.

# RN-14: identificacao, de e ate nao estao no caminho da rota: o FastAPI os
# procura depois do ? (parametros de consulta), como em
# GET /simulados/?identificacao=enem&de=2026-11-01. Todos opcionais (= None).
# Uma data em formato errado, o proprio FastAPI recusa (422).
@router.get("/", response_model=list[SimuladoPublico])
def listar(identificacao: str | None = None,
           de: date | None = None,
           ate: date | None = None,
           db: Session = Depends(get_db),
           usuario: Usuario = Depends(get_current_user)):
    return service.listar(db, usuario.id, identificacao=identificacao, de=de, ate=ate)

# `dados: SimuladoCriar`: o FastAPI le o corpo JSON e o Pydantic confere os
# campos ANTES de a funcao rodar (identificacao curta, data errada: 422). O
# model_dump() transforma o schema num dicionario, que o service recebe.
@router.post("/", response_model=SimuladoPublico, status_code=201)
def criar(dados: SimuladoCriar, db: Session = Depends(get_db),
          usuario: Usuario = Depends(get_current_user)):        
    return service.criar(db, {**dados.model_dump(), "usuario_id": usuario.id})
# RN-05: o usuario_id nunca vem do corpo -- vem de quem esta logado.

@router.get("/{simulado_id}", response_model=SimuladoPublico)
def buscar(simulado_id: int, db: Session = Depends(get_db),
           usuario: Usuario = Depends(get_current_user)):
    return service.buscar(db, simulado_id, usuario.id)

@router.patch("/{simulado_id}", response_model=SimuladoPublico)
def atualizar(
    simulado_id: int,
    dados: SimuladoAtualizar,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    # exclude_unset=True: so' os campos que vieram no pedido. O que nao veio
    # fica como estava no banco (e' o que faz o PATCH ser uma edicao parcial).
    return service.atualizar(
        db, simulado_id, dados.model_dump(exclude_unset=True), usuario.id
    )

# 204: deu certo, e a resposta vem sem corpo (nao ha o que devolver).
@router.delete("/{simulado_id}", status_code=204)
def desativar(simulado_id: int, db: Session = Depends(get_db),
              usuario: Usuario = Depends(get_current_user)):
    service.desativar(db, simulado_id, usuario.id)



# O controller dos primeiros encontros, com a lista em memoria, guardado como
# texto para comparar: as tres aspas fazem dele uma string solta. Nao roda.
"""
# backend/app/simulados/controller.py
from fastapi import APIRouter, HTTPException, status
from typing import List
from .schemas import SimuladoCriar, SimuladoPublico, SimuladoAtualizar

# Cria um roteador para agrupar as rotas de simulados
router = APIRouter(prefix="/simulados", tags=["Simulados"])

# Banco de mentira: uma lista em memória para armazenar os simulados.
# Isso será substituído por um banco de dados real na sequência
simulados_db: List[dict] = []

@router.post("/", response_model=SimuladoPublico, status_code=status.HTTP_201_CREATED)
def criar_simulado(dados: SimuladoCriar):
    
    Cria um novo simulado no sistema.
    
    novo_simulado = dados.model_dump()
    novo_simulado["id"] = len(simulados_db) + 1  # ID simples para dados em memória
    simulados_db.append(novo_simulado)
    return novo_simulado

@router.get("/", response_model=List[SimuladoPublico])
def listar_simulados():
    
    Lista todos os simulados cadastrados.
    
    return simulados_db

@router.get("/{simulado_id}", response_model=SimuladoPublico)
def buscar_simulado(simulado_id: int):
    
    Busca um simulado específico pelo seu ID.
    Retorna 404 se o simulado não for encontrado.
    
    for simulado in simulados_db:
        if simulado["id"] == simulado_id:
            return simulado
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulado não encontrado")

@router.patch("/{simulado_id}", response_model=SimuladoPublico)
def atualizar_simulado(simulado_id: int, dados: SimuladoAtualizar):
    
    Atualiza parcialmente um simulado existente pelo seu ID.
    Retorna 404 se o simulado não for encontrado.
    
    for simulado in simulados_db:
        if simulado["id"] == simulado_id:
            # Atualiza apenas os campos que foram enviados na requisição
            # exclude_unset=True garante que campos não enviados não sobrescrevam os existentes com None
            simulado.update(dados.model_dump(exclude_unset=True))
            return simulado
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulado não encontrado")

@router.delete("/{simulado_id}", status_code=status.HTTP_204_NO_CONTENT)
def apagar_simulado(simulado_id: int):
    
    Apaga um simulado existente pelo seu ID.
    Retorna 404 se o simulado não for encontrado.
    
    global simulados_db  # Necessário para modificar a lista global
    for i, simulado in enumerate(simulados_db):
        if simulado["id"] == simulado_id:
            del simulados_db[i]
            return
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulado não encontrado")

    """