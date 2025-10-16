"""Add HR and analytics tables

Revision ID: 005
Revises: 004
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '005'
down_revision = '004'

def upgrade():
    bind = op.get_bind()

    # Safe enum creation
    engagement_type = postgresql.ENUM(
        'contract', 'task_based', 'service_based', 'hybrid', 'full_time',
        name='engagement_type',
        create_type=False  # Prevent recreating it if already exists
    )
    engagement_type.create(bind, checkfirst=True)

    # Rate cards
    op.create_table(
        'rate_cards',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('employee_id', sa.Integer(), nullable=False),
        sa.Column('engagement_type', engagement_type, nullable=False),
        sa.Column('base_rate', sa.Numeric(10, 2), nullable=False),
        sa.Column('currency', sa.String(), server_default='KES'),
        sa.Column('rate_unit', sa.String(), nullable=False),
        sa.Column('skill_multiplier', sa.Numeric(3, 2), server_default='1.0'),
        sa.Column('certification_bonus', sa.Numeric(5, 2), server_default='0'),
        sa.Column('valid_from', sa.Date(), nullable=False),
        sa.Column('valid_until', sa.Date(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['employee_id'], ['users.id'])
    )

    # Employee profiles
    op.create_table(
        'employee_profiles',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('employee_code', sa.String(), unique=True, nullable=False),
        sa.Column('engagement_type', engagement_type, nullable=False),
        sa.Column('department', sa.String()),
        sa.Column('hire_date', sa.Date(), nullable=False),
        sa.Column('termination_date', sa.Date()),
        sa.Column('attendance_rate', sa.Numeric(5, 2), server_default='100'),
        sa.Column('certification_level', sa.String()),
        sa.Column('complaint_count', sa.Integer(), server_default='0'),
        sa.Column('quality_rating', sa.Numeric(3, 2), server_default='0'),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.text('now()')),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'])
    )

    # Payouts
    op.create_table(
        'payouts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('employee_id', sa.Integer(), nullable=False),
        sa.Column('task_id', sa.Integer()),
        sa.Column('project_id', sa.Integer()),
        sa.Column('period_start', sa.Date(), nullable=False),
        sa.Column('period_end', sa.Date(), nullable=False),
        sa.Column('base_amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('attendance_adjustment', sa.Numeric(10, 2), server_default='0'),
        sa.Column('quality_bonus', sa.Numeric(10, 2), server_default='0'),
        sa.Column('complaint_deduction', sa.Numeric(10, 2), server_default='0'),
        sa.Column('certification_bonus', sa.Numeric(10, 2), server_default='0'),
        sa.Column('sla_bonus', sa.Numeric(10, 2), server_default='0'),
        sa.Column('total_amount', sa.Numeric(10, 2), nullable=False),
        sa.Column('status', sa.String(), server_default='pending'),
        sa.Column('approved_by', sa.Integer()),
        sa.Column('approved_at', sa.DateTime(timezone=True)),
        sa.Column('paid_at', sa.DateTime(timezone=True)),
        sa.Column('notes', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['employee_id'], ['users.id']),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id']),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
        sa.ForeignKeyConstraint(['approved_by'], ['users.id'])
    )

    # Complaints
    op.create_table(
        'complaints',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('employee_id', sa.Integer(), nullable=False),
        sa.Column('task_id', sa.Integer()),
        sa.Column('complaint_type', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('severity', sa.String(), nullable=False),
        sa.Column('status', sa.String(), server_default='open'),
        sa.Column('is_valid', sa.Boolean()),
        sa.Column('resolution_notes', sa.Text()),
        sa.Column('reported_by', sa.Integer()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('resolved_at', sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(['employee_id'], ['users.id']),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id']),
        sa.ForeignKeyConstraint(['reported_by'], ['users.id'])
    )

    # Predictive alerts
    op.create_table(
        'predictive_alerts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('alert_type', sa.String(), nullable=False),
        sa.Column('entity_type', sa.String(), nullable=False),
        sa.Column('entity_id', sa.Integer(), nullable=False),
        sa.Column('severity', sa.String(), nullable=False),
        sa.Column('prediction', sa.Text(), nullable=False),
        sa.Column('confidence_score', sa.Numeric(5, 2), nullable=False),
        sa.Column('recommended_action', sa.Text()),
        sa.Column('is_acknowledged', sa.Boolean(), server_default=sa.text('false')),
        sa.Column('acknowledged_by', sa.Integer()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['acknowledged_by'], ['users.id'])
    )

    # Trends
    op.create_table(
        'trends',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('metric_name', sa.String(), nullable=False),
        sa.Column('metric_value', sa.Numeric(15, 2), nullable=False),
        sa.Column('period', sa.Date(), nullable=False),
        sa.Column('trend_direction', sa.String(), nullable=False),
        sa.Column('percent_change', sa.Numeric(5, 2), server_default='0'),
        sa.Column('metadata', sa.JSON()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'))
    )
    op.create_index('ix_trends_metric_period', 'trends', ['metric_name', 'period'])

def downgrade():
    op.drop_index('ix_trends_metric_period', table_name='trends')
    for table in ['trends', 'predictive_alerts', 'complaints', 'payouts', 'employee_profiles', 'rate_cards']:
        op.drop_table(table)
    op.execute('DROP TYPE IF EXISTS engagement_type CASCADE')
