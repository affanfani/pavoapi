"""Added new Column dp_collected in quote_accted table

Revision ID: 0130a2d9c544
Revises: 2d76f3b88b5e
Create Date: 2025-03-14 02:34:03.758078

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = '0130a2d9c544'
down_revision: Union[str, None] = '2d76f3b88b5e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.add_column('accepted_quotes',
        sa.Column('dp_collected', sa.Boolean(), nullable=True, server_default=expression.false()),
        schema='portal'
    )

def downgrade():
    op.drop_column('accepted_quotes', 'dp_collected', schema='portal')