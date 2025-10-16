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
    op.create_table(
        'bom_variances',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('product_id', sa.Integer(), nullable=False),
        sa.Column('expected_qty', sa.Integer(), nullable=False),
        sa.Column('actual_qty', sa.Integer(), nullable=False),
        sa.Column('variance_qty', sa.Integer(), nullable=False),
        sa.Column('variance_cost', sa.Numeric(10, 2), nullable=False),
        sa.Column('variance_percent', sa.Numeric(5, 2), nullable=False),
        sa.Column('approved', sa.Boolean(), default=False),
        sa.Column('approver_id', sa.Integer(), nullable=True),
        sa.Column('approval_notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['product_id'], ['products.id']),
        sa.ForeignKeyConstraint(['approver_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Technician KPIs table
    op.create_table(
        'technician_kpis',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('technician_id', sa.Integer(), nullable=False),
        sa.Column('period_start', sa.Date(), nullable=False),
        sa.Column('period_end', sa.Date(), nullable=False),
        sa.Column('tasks_assigned', sa.Integer(), default=0),
        sa.Column('tasks_completed', sa.Integer(), default=0),
        sa.Column('tasks_on_time', sa.Integer(), default=0),
        sa.Column('first_time_fixes', sa.Integer(), default=0),
        sa.Column('completion_rate', sa.Numeric(5, 2), default=0),
        sa.Column('on_time_rate', sa.Numeric(5, 2), default=0),
        sa.Column('ftfr', sa.Numeric(5, 2), default=0),
        sa.Column('avg_variance_pct', sa.Numeric(5, 2), default=0),
        sa.Column('csat_score', sa.Numeric(5, 2), nullable=True),
        sa.Column('total_score', sa.Numeric(5, 2), default=0),
        sa.Column('altitude_level', sa.Integer(), default=1),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['technician_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_tech_kpis_period', 'technician_kpis', ['technician_id', 'period_start'])
    
    # Project financials table
    op.create_table(
        'project_financials',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('project_id', sa.Integer(), nullable=False),
        sa.Column('material_cost', sa.Numeric(10, 2), default=0),
        sa.Column('labor_cost', sa.Numeric(10, 2), default=0),
        sa.Column('overhead_cost', sa.Numeric(10, 2), default=0),
        sa.Column('total_cost', sa.Numeric(10, 2), default=0),
        sa.Column('revenue', sa.Numeric(10, 2), default=0),
        sa.Column('gross_margin', sa.Numeric(10, 2), default=0),
        sa.Column('margin_percent', sa.Numeric(5, 2), default=0),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('project_id')
    )
    
    # Customer satisfaction table
    op.create_table(
        'customer_satisfaction',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('technician_id', sa.Integer(), nullable=False),
        sa.Column('rating', sa.Integer(), nullable=False),  # 1-5
        sa.Column('feedback', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['technician_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Add columns to tasks table
    op.add_column('tasks', sa.Column('material_cost', sa.Numeric(10, 2), default=0))
    op.add_column('tasks', sa.Column('labor_hours', sa.Numeric(5, 2), default=0))
    op.add_column('tasks', sa.Column('labor_cost', sa.Numeric(10, 2), default=0))
    op.add_column('tasks', sa.Column('has_variances', sa.Boolean(), default=False))

def downgrade():
    op.drop_column('tasks', 'has_variances')
    op.drop_column('tasks', 'labor_cost')
    op.drop_column('tasks', 'labor_hours')
    op.drop_column('tasks', 'material_cost')
    op.drop_table('customer_satisfaction')
    op.drop_table('project_financials')
    op.drop_table('technician_kpis')
    op.drop_table('bom_variances')