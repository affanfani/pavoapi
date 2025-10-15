"""rename file_analysis table to signed_agreement_file_analysis

Revision ID: e60286f11fe5
Revises: create_file_analysis_table
Create Date: 2025-10-08 16:50:06.824561

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e60286f11fe5'
down_revision: Union[str, None] = 'create_file_analysis_table'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.rename_table('file_analysis', 'signed_agreement_file_analysis')


def downgrade() -> None:
    op.rename_table('signed_agreement_file_analysis', 'file_analysis')
