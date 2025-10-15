"""sync migration state after merge conflicts

Revision ID: e96de3f11949
Revises: 1e69b09aa75a
Create Date: 2025-10-13 09:33:29.091482

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e96de3f11949'
down_revision: Union[str, Sequence[str], None] = '1e69b09aa75a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
