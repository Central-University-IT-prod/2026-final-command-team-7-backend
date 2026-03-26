"""fixes

Revision ID: ae56082991d3
Revises: 58eb53e24374
Create Date: 2026-03-15 17:10:13.089414

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ae56082991d3'
down_revision: Union[str, Sequence[str], None] = '58eb53e24374'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass

def downgrade() -> None:
    pass
