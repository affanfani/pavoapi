"""added payments table

Revision ID: 013aea7fb356
Revises: 581f408f27a4
Create Date: 2024-11-13 00:10:29.487054

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = '013aea7fb356'
down_revision: Union[str, None] = '581f408f27a4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create the payments table in the portal schema with updated column lengths
    op.create_table(
        'payments',
        sa.Column('id', sa.Integer, primary_key=True, autoincrement=True, nullable=False),
        sa.Column('payment_uid', sa.String(length=50), nullable=False),
        sa.Column('agency_uid', sa.String(length=35), nullable=False),
        sa.Column('status', sa.String(length=10), nullable=False, server_default='created'),
        sa.Column('payment_type', sa.String(length=50), nullable=False),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('transaction', sa.String(length=50), nullable=False),
        sa.Column('transaction_type', sa.String(length=50), nullable=False),
        sa.Column('company_name', sa.String(length=50), nullable=False),
        sa.Column('contact_name', sa.String(length=50), nullable=False),
        sa.Column('contact_email', sa.String(length=50), nullable=False),
        sa.Column('phone_number', sa.String(length=16), nullable=False),
        sa.Column('insured_name', sa.String(length=50), nullable=False),
        sa.Column('policy_number', sa.String(length=50), nullable=False),
        sa.Column('carrier_name', sa.String(length=50), nullable=False),
        sa.Column('coverage_type', sa.String(length=50), nullable=False),
        sa.Column('policy_holder_address', sa.String(length=200), nullable=False),
        sa.Column('policy_holder_city', sa.String(length=50), nullable=False),
        sa.Column('policy_holder_state', sa.String(length=2), nullable=False),
        sa.Column('policy_holder_zip_code', sa.String(length=5), nullable=False),
        sa.Column('policy_holder_email', sa.String(length=50), nullable=False),
        sa.Column('policy_effective_date', sa.String(length=50), nullable=False),
        sa.Column('payment_description', sa.String(length=100), nullable=True),
        sa.Column('account_number', sa.String(length=30), nullable=False),
        sa.Column('memo', sa.String(length=50), nullable=False),
        sa.Column('payment_amount', sa.Integer, nullable=False),
        sa.Column('due_date', sa.String(length=50), nullable=False),
        sa.Column('statement_path', sa.String(length=2000), nullable=False),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, nullable=True),
        sa.Column('deleted_at', sa.DateTime, nullable=True),
        schema='portal'
    )



def downgrade() -> None:
    # Drop the payments table in the portal schema
    op.drop_table('payments', schema='portal')
