"""Refactor HR models to use employee_profiles(id) instead of users(id)

Revision ID: 20251014_hr_employee_refactor
Revises: d95bbdd22c49
Create Date: 2025-10-14
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.engine.reflection import Inspector

# Revision identifiers
revision = "20251014_hr_employee_refactor"
down_revision = "d95bbdd22c49"
branch_labels = None
depends_on = None


def drop_fk_if_exists(connection, table_name, constraint_name):
    """Helper: Drop a foreign key if it exists on a given table."""
    inspector = Inspector.from_engine(connection)
    fks = [fk["name"] for fk in inspector.get_foreign_keys(table_name)]
    if constraint_name in fks:
        op.drop_constraint(constraint_name, table_name=table_name, type_="foreignkey")
        print(f"✅ Dropped FK: {constraint_name} on {table_name}")
    else:
        print(f"⚠️ Skipping: {constraint_name} not found on {table_name}")


def upgrade():
    connection = op.get_bind()

    # ======================================================
    # 1. Create employee_profiles table
    # ======================================================
    op.create_table(
        "employee_profiles",
        sa.Column("id", sa.Integer(), primary_key=True, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("role_id", sa.Integer(), sa.ForeignKey("roles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("employee_code", sa.String(), nullable=False, unique=True, index=True),
        sa.Column("engagement_type", sa.String(), nullable=False),
        sa.Column("department", sa.String(), nullable=True),
        sa.Column("designation", sa.String(), nullable=True),
        sa.Column("hire_date", sa.Date(), nullable=False),
        sa.Column("contract_end_date", sa.Date(), nullable=True),
        sa.Column("termination_date", sa.Date(), nullable=True),
        sa.Column("emergency_contact_name", sa.String(), nullable=True),
        sa.Column("emergency_contact_phone", sa.String(), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("attendance_rate", sa.Numeric(5, 2), server_default="100.00"),
        sa.Column("quality_rating", sa.Numeric(3, 2), server_default="0.00"),
        sa.Column("complaint_count", sa.Integer(), server_default="0"),
        sa.Column("certification_level", sa.String(), nullable=True),
        sa.Column("bank_name", sa.String(), nullable=True),
        sa.Column("bank_account", sa.String(), nullable=True),
        sa.Column("tax_id", sa.String(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("TRUE")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )

    # ======================================================
    # 2. Drop old FKs referencing users(id)
    # ======================================================
    tables = ["rate_cards", "payouts", "complaints", "attendance_records", "leave_requests"]
    for t in tables:
        old_fk = f"{t}_employee_id_fkey"
        drop_fk_if_exists(connection, t, old_fk)

    # ======================================================
    # 3. Rebind employee_id → employee_profiles(id)
    # ======================================================
    for t in tables:
        op.create_foreign_key(
            f"fk_{t}_employee_profiles",
            source_table=t,
            referent_table="employee_profiles",
            local_cols=["employee_id"],
            remote_cols=["id"],
            ondelete="CASCADE",
        )

    # ======================================================
    # 4. payouts.approved_by → users(id)
    # ======================================================
    drop_fk_if_exists(connection, "payouts", "payouts_approved_by_fkey")
    op.create_foreign_key(
        "fk_payouts_approved_by_users",
        source_table="payouts",
        referent_table="users",
        local_cols=["approved_by"],
        remote_cols=["id"],
        ondelete="SET NULL",
    )

    # ======================================================
    # 5. Skip leave_requests.approved_by (no such column)
    # ======================================================
    print("ℹ️ Skipping leave_requests.approved_by — column not found.")


def downgrade():
    connection = op.get_bind()
    tables = ["rate_cards", "payouts", "complaints", "attendance_records", "leave_requests"]

    # Drop new FKs to employee_profiles
    for t in tables:
        drop_fk_if_exists(connection, t, f"fk_{t}_employee_profiles")

    # Restore employee_id → users(id)
    for t in tables:
        op.create_foreign_key(
            f"{t}_employee_id_fkey",
            source_table=t,
            referent_table="users",
            local_cols=["employee_id"],
            remote_cols=["id"],
            ondelete="CASCADE",
        )

    # Restore payouts.approved_by → users(id)
    drop_fk_if_exists(connection, "payouts", "fk_payouts_approved_by_users")
    op.create_foreign_key(
        "payouts_approved_by_fkey",
        source_table="payouts",
        referent_table="users",
        local_cols=["approved_by"],
        remote_cols=["id"],
        ondelete="SET NULL",
    )

    # Drop employee_profiles table
    op.drop_table("employee_profiles")
