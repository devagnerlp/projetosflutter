from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from . import service
from ..seguranca import get_current_user
from ..usuarios.models import Usuario
from .schemas import SimuladoAtualizar, SimuladoCriar, SimuladoPublico

router = APIRouter(prefix="/simulados", tags=["Simulados"], 
                   dependencies=[Depends(get_current_user)])

# Nenhum `if` de regra e nenhum `try` aqui: as recusas do Service viram
# HTTP no tradutor registrado no main.py, uma vez para todas as rotas.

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
    return service.atualizar(
        db, simulado_id, dados.model_dump(exclude_unset=True), usuario.id
    )

@router.delete("/{simulado_id}", status_code=204)
def desativar(simulado_id: int, db: Session = Depends(get_db),
              usuario: Usuario = Depends(get_current_user)):
    service.desativar(db, simulado_id, usuario.id)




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