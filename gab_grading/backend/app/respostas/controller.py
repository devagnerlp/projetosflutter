from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..seguranca import get_current_user
from ..usuarios.models import Usuario
from . import boletim
from .fachada import CorrecaoFacade, obter_correcao
from .schema import LinhaDoBoletim, RespostaPublica, RespostasLote, ResultadoPublico, TurmaCorrigida

# As respostas sao de UM aluno em UM simulado: os dois ids vem do caminho.
router = APIRouter(
    prefix="/simulados/{simulado_id}/alunos/{aluno_id}",
    tags=["Respostas e correcao"],
    dependencies=[Depends(get_current_user)],
)


@router.get("/respostas", response_model=list[RespostaPublica])
def listar(
    simulado_id: int,
    aluno_id: int,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
    fachada: CorrecaoFacade = Depends(obter_correcao),
):
    return fachada.listar(db, usuario, simulado_id, aluno_id)


@router.put("/respostas", response_model=list[RespostaPublica])
def lancar(
    simulado_id: int,
    aluno_id: int,
    dados: RespostasLote,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
    fachada: CorrecaoFacade = Depends(obter_correcao),
):
    # PUT: o gabarito do aluno e' substituido por inteiro, nao acrescentado.
    itens = [item.model_dump() for item in dados.respostas]
    return fachada.lancar(db, usuario, simulado_id, aluno_id, itens)


@router.get("/resultado", response_model=ResultadoPublico)
def corrigir(
    simulado_id: int,
    aluno_id: int,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
    fachada: CorrecaoFacade = Depends(obter_correcao),
):
    return fachada.corrigir(db, usuario, simulado_id, aluno_id)


# A correcao por turma: as turmas ja' corrigidas num simulado, e o boletim de
# uma turma (a nota de cada aluno). Outro prefixo, por isso outro router.
router_por_turma = APIRouter(
    prefix="/simulados/{simulado_id}/turmas",
    tags=["Correcao por turma"],
    dependencies=[Depends(get_current_user)],
)


@router_por_turma.get("/", response_model=list[TurmaCorrigida])
def turmas_corrigidas(
    simulado_id: int,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return boletim.turmas_corrigidas(db, usuario, simulado_id)


@router_por_turma.get("/{turma_id}/boletim", response_model=list[LinhaDoBoletim])
def boletim_da_turma(
    simulado_id: int,
    turma_id: int,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
    fachada: CorrecaoFacade = Depends(obter_correcao),
):
    # A mesma fachada que a rota /resultado recebe: o boletim e' o segundo
    # cliente dela.
    return boletim.da_turma(fachada, db, usuario, simulado_id, turma_id)
