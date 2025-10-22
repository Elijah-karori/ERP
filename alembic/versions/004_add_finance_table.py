# alembic/versions/003_finance_performance.py
"""Add finance and performance tracking

Revision ID: 003
Revises: 1cc7bfaf20df
Create Date: 2024-10-13 10:54:27.216714
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '004'
down_revision = '1cc7bfaf20df'

def upgrade():
    # BOM Variances table
    
    pass
def downgrade():
    pass