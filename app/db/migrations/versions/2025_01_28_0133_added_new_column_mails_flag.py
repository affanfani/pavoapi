"""Added new column mails_flag.

Revision ID: eb8ef8290ba6
Revises: 4a5008a15301
Create Date: 2025-01-28 01:33:49.519465

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'eb8ef8290ba6'
down_revision: Union[str, None] = '4a5008a15301'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    # Add mails_flag column to the users table
    op.add_column(
        "users",
        sa.Column(
            "mails_flag", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        schema="portal",
    )


def downgrade():
    # Remove mails_flag column from the users table
    op.drop_column("users", "mails_flag", schema="portal")