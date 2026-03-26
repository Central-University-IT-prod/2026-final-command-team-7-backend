"""fixes

Revision ID: dc41b05e8f48
Revises: e7a495139593
Create Date: 2026-03-15 16:57:03.197680

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'dc41b05e8f48'
down_revision: Union[str, Sequence[str], None] = 'e7a495139593'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('avatar_id', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'avatar_id')