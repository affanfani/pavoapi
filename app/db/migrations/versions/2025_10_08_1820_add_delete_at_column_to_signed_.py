"""add delete_at column to signed_agreement_file_analysis

Revision ID: a1484d785be9
Revises: a7ee9a760a6a
Create Date: 2025-10-08 18:20:10.481993

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'a1484d785be9'
down_revision = 'a7ee9a760a6a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('signed_agreement_file_analysis', sa.Column('deleted_at', sa.DateTime(), nullable=True))


def downgrade() -> None:
    op.drop_column('signed_agreement_file_analysis', 'deleted_at')
