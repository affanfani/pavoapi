"""create file_analysis table

Revision ID: create_file_analysis_table
Revises: 0130a2d9c544
Create Date: 2025-10-08 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'create_file_analysis_table'
down_revision = '0130a2d9c544'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Crear tipo ENUM para AnalysisStatus
    analysis_status_enum = sa.Enum('pending', 'success', 'failed', name='analysisstatus')
    analysis_status_enum.create(op.get_bind())

    # Crear tabla file_analysis
    op.create_table(
        'file_analysis',
        sa.Column('uuid', sa.String(36), primary_key=True, index=True),
        sa.Column('s3_key', sa.String(512), nullable=False),
        sa.Column('application_uid', sa.String(35), nullable=True),
        sa.Column('status', analysis_status_enum, nullable=False, server_default='pending'),
        sa.Column('result', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
    )

def downgrade() -> None:
    op.drop_table('file_analysis')
    sa.Enum(name='analysisstatus').drop(op.get_bind())
