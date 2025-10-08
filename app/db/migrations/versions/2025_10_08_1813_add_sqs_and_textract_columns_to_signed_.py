"""add sqs and textract columns to signed_agreement_file_analysis

Revision ID: a7ee9a760a6a
Revises: e60286f11fe5
Create Date: 2025-10-08 18:13:04.867730

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = 'a7ee9a760a6a'
down_revision = 'e60286f11fe5'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('signed_agreement_file_analysis', sa.Column('sqs_message_id', sa.String(100), nullable=True))
    op.add_column('signed_agreement_file_analysis', sa.Column('textract_quote_id', sa.String(50), nullable=True))
    op.add_column('signed_agreement_file_analysis', sa.Column('matched_quote_uid', sa.String(36), nullable=True))


def downgrade() -> None:
    op.drop_column('signed_agreement_file_analysis', 'matched_quote_uid')
    op.drop_column('signed_agreement_file_analysis', 'textract_quote_id')
    op.drop_column('signed_agreement_file_analysis', 'sqs_message_id')
