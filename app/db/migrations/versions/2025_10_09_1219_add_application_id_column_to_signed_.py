"""Add application_id column to signed_agreement_file_analysis

Revision ID: 93676562cd6a
Revises: a1484d785be9
Create Date: 2025-10-09 12:19:32.933619

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '93676562cd6a'
down_revision = 'a1484d785be9'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('signed_agreement_file_analysis', sa.Column('application_id', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('signed_agreement_file_analysis', 'application_id')