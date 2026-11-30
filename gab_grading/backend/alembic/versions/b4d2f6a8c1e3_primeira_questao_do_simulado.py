"""primeira questao do simulado

Revision ID: b4d2f6a8c1e3
Revises: a7c3e91f0b2d
Create Date: 2026-11-30 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b4d2f6a8c1e3'
down_revision: Union[str, Sequence[str], None] = 'a7c3e91f0b2d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# A coluna nasce NOT NULL com o valor padrao 1 no proprio banco (server_default):
# os simulados que ja' existem ficam com 1, que e' como eles ja' numeravam.


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'simulados',
        sa.Column('primeira_questao', sa.Integer(), nullable=False, server_default='1'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    # O SQLite nao sabe apagar coluna direto: o batch_alter_table recria a tabela.
    with op.batch_alter_table('simulados') as batch:
        batch.drop_column('primeira_questao')
