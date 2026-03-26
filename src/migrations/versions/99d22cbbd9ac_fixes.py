"""fixes

Revision ID: 99d22cbbd9ac
Revises: dc41b05e8f48
Create Date: 2026-03-15 17:00:30.497181

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '99d22cbbd9ac'
down_revision: Union[str, Sequence[str], None] = 'dc41b05e8f48'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass

def downgrade() -> None:
    pass
