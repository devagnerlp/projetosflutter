from datetime import date

from sqlalchemy.orm import Session

from .models import Simulado

# A UNICA parte do sistema que sabe que existe um banco. Não pode ter 'db.query` fora daqui, senão a camada vazou.

def listar(
    db: Session,
    apenas_ativos: bool = True,
    usuario_id: int | None = None,
    identificacao: str | None = None,
    de: date | None = None,
    ate: date | None = None,
):
    # A consulta e' montada aos poucos: cada filtro so' entra se foi pedido, e
    # nada vai ao banco ate' o .all() do fim.
    consulta = db.query(Simulado)
    if usuario_id is not None:
        consulta = consulta.filter(Simulado.usuario_id == usuario_id)
    if apenas_ativos:
        consulta = consulta.filter(Simulado.ativo == True)  # noqa: E712 (pela redução de linhas, o linter reclama do '== True')
    if identificacao:
        # RN-14: ilike e' o LIKE que nao liga para maiuscula; os % aceitam o
        # pedaco em qualquer lugar da identificacao ("enem" acha "ENEM 2026").
        consulta = consulta.filter(Simulado.identificacao.ilike(f"%{identificacao}%"))
    if de is not None:
        consulta = consulta.filter(Simulado.data_aplicacao >= de)
    if ate is not None:
        consulta = consulta.filter(Simulado.data_aplicacao <= ate)
    return consulta.order_by(Simulado.id).all()

def buscar(db: Session, simulado_id: int):
    return db.query(Simulado).filter(Simulado.id == simulado_id).first()

def criar(db: Session, dados: dict):
    # O ** abre o dicionario em argumentos: Simulado(identificacao=..., ...).
    # O add poe a linha na sessao, e o commit grava no banco de verdade.
    simulado = Simulado(**dados)
    db.add(simulado)
    db.commit()
    db.refresh(simulado)   # o id nasce no banco; sem isto ele vem None
    return simulado

def atualizar(db: Session, simulado: Simulado, mudancas: dict):
    # setattr(simulado, "identificacao", "X") e' o mesmo que
    # simulado.identificacao = "X": muda so' os campos que vieram.
    for campo, valor in mudancas.items():
        setattr(simulado, campo, valor)
    db.commit()
    db.refresh(simulado)
    return simulado

def desativar(db: Session, simulado: Simulado):
    # RN09: nunca remove de verdade -- so marca como inativo.
    simulado.ativo = False
    db.commit()
    db.refresh(simulado)
    return simulado