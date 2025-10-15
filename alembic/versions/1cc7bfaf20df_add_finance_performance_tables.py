"""add_finance_performance_tables

Revision ID: 1cc7bfaf20df
Revises: e96de3f11949
Create Date: 2025-10-13 10:54:27.216714

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1cc7bfaf20df'
down_revision: Union[str, Sequence[str], None] = 'e96de3f11949'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
