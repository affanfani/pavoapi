"""merge_multiple_migration_heads

Revision ID: 78bb291b7ec5
Revises: 66bcf3e2a267, 93676562cd6a
Create Date: 2025-12-02 11:02:27.041586

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '78bb291b7ec5'
down_revision: Union[str, None] = ('66bcf3e2a267', '93676562cd6a')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
