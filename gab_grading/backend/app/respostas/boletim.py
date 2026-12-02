"""A correcao por turma: as turmas ja' corrigidas e o boletim de uma turma.

O professor aplica o simulado numa turma e corrige aluno por aluno. Aqui
moram as duas perguntas que a tela da correcao faz:

- quais turmas ja' foram corrigidas neste simulado (turmas_corrigidas);
- qual e' a nota de cada aluno desta turma neste simulado (da_turma).

O boletim nao refaz a conta da nota: para cada aluno, ele pede a correcao a'
CorrecaoFacade, a mesma que a rota do resultado de um aluno usa. A fachada
passa a ter dois clientes de verdade: a rota /resultado e o boletim.
"""
from ..alunos import service as alunos_service
from ..simulados import service as simulados_service
from . import service as respostas_service


def turmas_corrigidas(db, usuario, simulado_id):
    """As turmas com algum aluno corrigido, e quantos de quantos ja' foram."""
    # O simulado tem que ser do usuario (o de outra pessoa da' 404).
    simulados_service.buscar(db, simulado_id, usuario.id)
    linhas = []
    for turma, corrigidos in respostas_service.turmas_corrigidas(db, simulado_id, usuario.id):
        total = len(alunos_service.listar(db, usuario, turma.id))
        linhas.append({"id": turma.id, "nome": turma.nome, "corrigidos": corrigidos, "total": total})
    return linhas


def da_turma(fachada, db, usuario, simulado_id, turma_id):
    """Uma linha por aluno da turma: o nome e o resultado (ou None, sem respostas)."""
    # O simulado e a turma tem que ser do usuario (os de outra pessoa dao 404).
    simulados_service.buscar(db, simulado_id, usuario.id)
    linhas = []
    for aluno in alunos_service.listar(db, usuario, turma_id):
        # Aluno sem resposta nenhuma ainda nao foi corrigido: a nota dele
        # seria 0, mas 0 aqui enganaria. Por isso, None.
        respondeu = fachada.listar(db, usuario, simulado_id, aluno.id)
        resultado = fachada.corrigir(db, usuario, simulado_id, aluno.id) if respondeu else None
        linhas.append({"aluno_id": aluno.id, "nome": aluno.nome, "resultado": resultado})
    return linhas
