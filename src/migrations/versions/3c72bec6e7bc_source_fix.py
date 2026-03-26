"""source fix

Revision ID: 3c72bec6e7bc
Revises: 2c9d04b3e5c5
Create Date: 2026-03-15 23:24:11.271307

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3c72bec6e7bc'
down_revision: Union[str, Sequence[str], None] = '2c9d04b3e5c5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        'reports',
        'source_id',
        existing_type=sa.VARCHAR(),
        type_=sa.Integer(),
        existing_nullable=False,
        postgresql_using='source_id::integer',
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        'reports',
        'source_id',
        existing_type=sa.Integer(),
        type_=sa.VARCHAR(),
        existing_nullable=False,
        postgresql_using='source_id::varchar',
    )