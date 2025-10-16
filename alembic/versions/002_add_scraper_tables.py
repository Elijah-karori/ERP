"""Add scraper tables

Revision ID: 002
Revises: 001
Create Date: 2024-10-07 10:00:00.000000
"""
from alembic import op
import sqlalchemy as sa

revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Create scraper_runs table
    op.create_table(
        'scraper_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('supplier_id', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('products_scraped', sa.Integer(), nullable=True),
        sa.Column('products_updated', sa.Integer(), nullable=True),
        sa.Column('products_added', sa.Integer(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('execution_time', sa.Numeric(10, 2), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['supplier_id'], ['suppliers.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_scraper_runs_supplier'), 'scraper_runs', ['supplier_id'], unique=False)
    
    # Create product_price_history table
    op.create_table(
        'product_price_history',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('product_id', sa.Integer(), nullable=False),
        sa.Column('old_price', sa.Numeric(10, 2), nullable=False),
        sa.Column('new_price', sa.Numeric(10, 2), nullable=False),
        sa.Column('price_change', sa.Numeric(10, 2), nullable=False),
        sa.Column('price_change_percent', sa.Numeric(5, 2), nullable=False),
        sa.Column('recorded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['product_id'], ['products.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_price_history_product'), 'product_price_history', ['product_id'], unique=False)
    
    # Add new columns to suppliers table
    op.add_column('suppliers', sa.Column('scraper_config', sa.JSON(), nullable=True))
    op.add_column('suppliers', sa.Column('last_scraped_at', sa.DateTime(timezone=True), nullable=True))
    
    # Add new columns to products table
    op.add_column('products', sa.Column('image_url', sa.String(), nullable=True))
    op.add_column('products', sa.Column('specifications', sa.JSON(), nullable=True))
    op.add_column('products', sa.Column('stock_status', sa.String(), nullable=True))
    op.add_column('products', sa.Column('supplier_product_url', sa.String(), nullable=True))

def downgrade() -> None:
    op.drop_column('products', 'supplier_product_url')
    op.drop_column('products', 'stock_status')
    op.drop_column('products', 'specifications')
    op.drop_column('products', 'image_url')
    op.drop_column('suppliers', 'last_scraped_at')
    op.drop_column('suppliers', 'scraper_config')
    op.drop_table('product_price_history')
    op.drop_table('scraper_runs')
