"""add approved column to carriers and intermediaries

Revision ID: 2025_04_16_2316
Revises: 2025_03_06_1650_add_meta_data_to_signatures
Create Date: 2025-04-16 23:16:38.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '2025_04_16_2316'
down_revision = '2d76f3b88b5e'
branch_labels = None
depends_on = None


def upgrade():
    # Add approved column to carriers table
    op.add_column('carriers', sa.Column('approved', sa.Boolean(), nullable=True, server_default='0'))
    
    # Add approved column to intermediaries table
    op.add_column('intermediaries', sa.Column('approved', sa.Boolean(), nullable=True, server_default='0'))


def downgrade():
    # Remove approved column from carriers table
    op.drop_column('carriers', 'approved')
    
    # Remove approved column from intermediaries table
    op.drop_column('intermediaries', 'approved')