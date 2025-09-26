"""Bridge migration to fix revision mismatch

Revision ID: 90acadfff006
Revises: 0130a2d9c544
Create Date: 2025-09-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '90acadfff006'
down_revision: Union[str, None] = '0130a2d9c544'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Empty bridge migration - no operations needed
    pass


def downgrade() -> None:
    # Empty bridge migration - no operations needed
    pass