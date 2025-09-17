"""Add valid_referral_codes table

Revision ID: 66bcf3e2a267
Revises: 0130a2d9c544
Create Date: 2025-09-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '66bcf3e2a267'
down_revision: Union[str, None] = '0130a2d9c544'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # TODO: Implement table creation in Task 2
    pass


def downgrade() -> None:
    # TODO: Implement table drop in Task 2
    pass