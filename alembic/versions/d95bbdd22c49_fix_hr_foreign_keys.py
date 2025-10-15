"""fix_hr_foreign_keys_and_create_missing_tables

Revision ID: d95bbdd22c49
Revises: 005
Create Date: 2025-10-14 10:43:30.983772
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect, text

# revision identifiers, used by Alembic.
revision: str = 'd95bbdd22c49'
down_revision: Union[str, Sequence[str], None] = '005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def table_exists(conn, table_name: str) -> bool:
    """Utility to check if a table exists"""
    insp = inspect(conn)
    return table_name in insp.get_table_names()


def upgrade():
    conn = op.get_bind()
    insp = inspect(conn)

    # --- Create missing tables (from your models) ---
    # Example for attendance_records, payouts, complaints, rate_cards, leave_requests

    if not table_exists(conn, "employee_profiles"):
        op.create_table(
            'employee_profiles',
            sa.Column('id', sa.Integer, primary_key=True),
            sa.Column('user_id', sa.Integer, nullable=False),
            sa.Column('employee_code', sa.String, nullable=False),
            sa.Column('hire_date', sa.Date, nullable=False),
            sa.Column('is_active', sa.Boolean, server_default=sa.text('true')),
            sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE')
        )

    if not table_exists(conn, "attendance_records"):
        op.create_table(
            'attendance_records',
            sa.Column('id', sa.Integer, primary_key=True),
            sa.Column('employee_id', sa.Integer, nullable=False),
            sa.Column('date', sa.Date),
            sa.Column('status', sa.String),
            sa.ForeignKeyConstraint(['employee_id'], ['users.id'], ondelete='CASCADE')
        )

    if not table_exists(conn, "rate_cards"):
        op.create_table(
            'rate_cards',
            sa.Column('id', sa.Integer, primary_key=True),
            sa.Column('employee_id', sa.Integer, nullable=False),
            sa.Column('rate', sa.Numeric(10, 2)),
            sa.ForeignKeyConstraint(['employee_id'], ['users.id'], ondelete='CASCADE')
        )

    if not table_exists(conn, "payouts"):
        op.create_table(
            'payouts',
            sa.Column('id', sa.Integer, primary_key=True),
            sa.Column('employee_id', sa.Integer, nullable=False),
            sa.Column('amount', sa.Numeric(10, 2)),
            sa.ForeignKeyConstraint(['employee_id'], ['users.id'], ondelete='CASCADE')
        )

    if not table_exists(conn, "complaints"):
        op.create_table(
            'complaints',
            sa.Column('id', sa.Integer, primary_key=True),
            sa.Column('employee_id', sa.Integer, nullable=False),
            sa.Column('description', sa.Text),
            sa.ForeignKeyConstraint(['employee_id'], ['users.id'], ondelete='CASCADE')
        )

    if not table_exists(conn, "leave_requests"):
        op.create_table(
            'leave_requests',
            sa.Column('id', sa.Integer, primary_key=True),
            sa.Column('employee_id', sa.Integer, nullable=False),
            sa.Column('start_date', sa.Date),
            sa.Column('end_date', sa.Date),
            sa.ForeignKeyConstraint(['employee_id'], ['users.id'], ondelete='CASCADE')
        )

    # --- Update foreign keys safely ---
    target_tables = [
        'rate_cards',
        'payouts',
        'complaints',
        'attendance_records',
        'leave_requests',
    ]

    for table in target_tables:
        if table_exists(conn, table):
            fk_name = f"{table}_employee_id_fkey"
            # Drop old FK if exists
            try:
                op.drop_constraint(fk_name, table, type_='foreignkey')
            except Exception:
                pass
            # Create new FK to users.id
            op.create_foreign_key(fk_name, table, 'users', ['employee_id'], ['id'], ondelete='CASCADE')


def downgrade():
    conn = op.get_bind()

    target_tables = [
        'rate_cards',
        'payouts',
        'complaints',
        'attendance_records',
        'leave_requests',
    ]

    for table in target_tables:
        if table_exists(conn, table):
            fk_name = f"{table}_employee_id_fkey"
            op.drop_constraint(fk_name, table, type_='foreignkey')
            op.create_foreign_key(fk_name, table, 'employee_profiles', ['employee_id'], ['id'], ondelete='CASCADE')
