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
down_revision: Union[str, None] = '90acadfff006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create valid_referral_codes table with ultra-simple structure
    op.create_table('valid_referral_codes',
        sa.Column('referral_code', sa.String(128), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('referral_code'),
        schema='portal'
    )


def downgrade() -> None:
    # Drop the valid_referral_codes table
    op.drop_table('valid_referral_codes', schema='portal')