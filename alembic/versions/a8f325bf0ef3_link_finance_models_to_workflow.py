"""link finance models to workflow

Revision ID: a8f325bf0ef3
Revises: 67e946a92e31
Create Date: 2025-10-18 20:11:57.204011

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a8f325bf0ef3'
down_revision: Union[str, Sequence[str], None] = '67e946a92e31'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("purchases", sa.Column("workflow_instance_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_purchases_workflow_instance", "purchases", "workflow_instances",
        ["workflow_instance_id"], ["id"], ondelete="SET NULL"
    )

    op.add_column("bom_variances", sa.Column("workflow_instance_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_bom_variances_workflow_instance", "bom_variances", "workflow_instances",
        ["workflow_instance_id"], ["id"], ondelete="SET NULL"
    )

def downgrade():
    op.drop_constraint("fk_bom_variances_workflow_instance", "bom_variances", type_="foreignkey")
    op.drop_column("bom_variances", "workflow_instance_id")

    op.drop_constraint("fk_purchases_workflow_instance", "purchases", type_="foreignkey")
    op.drop_column("purchases", "workflow_instance_id")