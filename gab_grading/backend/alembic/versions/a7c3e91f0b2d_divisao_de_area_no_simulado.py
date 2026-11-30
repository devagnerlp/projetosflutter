"""divisao de area no simulado

Revision ID: a7c3e91f0b2d
Revises: dcbec01cd011
Create Date: 2026-11-25 21:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a7c3e91f0b2d'
down_revision: Union[str, Sequence[str], None] = 'dcbec01cd011'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# As duas colunas nascem vazias (nullable): os simulados que ja' existem no
# banco ficam sem divisao, e continuam funcionando como antes. Nenhum dado
# existente e' alterado.


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('simulados', sa.Column('tipo_divisao', sa.String(length=30), nullable=True))
    op.add_column('simulados', sa.Column('dados_divisao', sa.JSON(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    # O SQLite nao sabe apagar coluna direto: o batch_alter_table recria a
    # tabela sem elas. No PostgreSQL, vira um DROP COLUMN comum.
    with op.batch_alter_table('simulados') as batch:
        batch.drop_column('dados_divisao')
        batch.drop_column('tipo_divisao')
