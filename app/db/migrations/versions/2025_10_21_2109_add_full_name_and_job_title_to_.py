"""add full_name and job_title to signatures

Revision ID: f93ef15886ec
Revises: 0130a2d9c544
Create Date: 2025-10-21 21:09:40.142574

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f93ef15886ec'
down_revision: Union[str, None] = '0130a2d9c544'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.add_column('signatures', sa.Column('full_name', sa.String(length=128), nullable=True))
    op.add_column('signatures', sa.Column('job_title', sa.String(length=128), nullable=True))

def downgrade():
    op.drop_column('signatures', 'full_name')
    op.drop_column('signatures', 'job_title')
