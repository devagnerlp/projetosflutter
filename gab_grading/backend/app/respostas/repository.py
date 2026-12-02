from sqlalchemy import func
from sqlalchemy.orm import Session

from ..alunos.models import Aluno
from ..questoes.models import Questao
from ..turma.models import Turma
from .models import Resposta

# A UNICA parte do sistema que sabe que existe uma tabela respostas.


def listar_do_aluno(db: Session, aluno_id: int, simulado_id: int):
    # So' as respostas de questoes DESTE simulado (a resposta aponta para a
    # questao, e a questao e' que aponta para o simulado).
    return (
        db.query(Resposta)
        .join(Questao, Resposta.questao_id == Questao.id)
        .filter(Resposta.aluno_id == aluno_id, Questao.simulado_id == simulado_id)
        .order_by(Questao.numero_questao)
        .all()
    )


def substituir(db: Session, aluno_id: int, questao_ids: list[int], novas: list[tuple]):
    """Troca as respostas do aluno nas questoes dadas pelas novas, de uma vez.

    novas: lista de (questao_id, alternativa). Apaga as antigas e grava as
    novas num commit so': ou entra tudo, ou nada.
    """
    (
        db.query(Resposta)
        .filter(Resposta.aluno_id == aluno_id, Resposta.questao_id.in_(questao_ids))
        .delete(synchronize_session=False)
    )
    for questao_id, alternativa in novas:
        db.add(
            Resposta(
                aluno_id=aluno_id,
                questao_id=questao_id,
                alternativa_escolhida=alternativa,
            )
        )
    db.commit()


def turmas_com_respostas(db: Session, simulado_id: int, usuario_id: int):
    """As turmas do usuario com algum aluno que ja' tem respostas neste simulado.

    Devolve uma lista de (turma, quantos alunos dela tem respostas). Nao existe
    uma tabela "simulado aplicado na turma": o banco ja' sabe disso pelas
    respostas. O caminho e' resposta -> questao (do simulado) e resposta ->
    aluno -> turma (do usuario). So' turmas e alunos ativos contam.
    """
    return (
        db.query(Turma, func.count(func.distinct(Aluno.id)))
        .join(Aluno, Aluno.turma_id == Turma.id)
        .join(Resposta, Resposta.aluno_id == Aluno.id)
        .join(Questao, Resposta.questao_id == Questao.id)
        .filter(
            Questao.simulado_id == simulado_id,
            Turma.usuario_id == usuario_id,
            Turma.ativo == True,  # noqa: E712
            Aluno.ativo == True,  # noqa: E712
        )
        .group_by(Turma.id)
        .order_by(Turma.nome)
        .all()
    )
