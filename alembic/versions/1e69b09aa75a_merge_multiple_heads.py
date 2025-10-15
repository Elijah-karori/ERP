"""Merge multiple heads

Revision ID: 1e69b09aa75a
Revises: 002
Create Date: 2025-10-12 23:52:37.326915

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1e69b09aa75a'
down_revision: Union[str, Sequence[str], None] = ('003')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
