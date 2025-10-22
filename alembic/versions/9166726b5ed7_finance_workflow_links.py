"""finance_workflow_links

Revision ID: 9166726b5ed7
Revises: a8f325bf0ef3
Create Date: 2025-10-19 19:12:51.976785

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9166726b5ed7'
down_revision: Union[str, Sequence[str], None] = 'a8f325bf0ef3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    # Add workflow_instance_id to bom_variances
    op.add_column('bom_variances', sa.Column('workflow_instance_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_bom_variances_workflow_instance', 'bom_variances', 'workflow_instances', ['workflow_instance_id'], ['id'], ondelete='SET NULL')

    # Add workflow_instance_id to purchases (optional)
    op.add_column('purchases', sa.Column('workflow_instance_id', sa.Integer(), nullable=True))
    op.create_foreign_key('fk_purchases_workflow_instance', 'purchases', 'workflow_instances', ['workflow_instance_id'], ['id'], ondelete='SET NULL')

    # Create workflow_actions audit table if not existing
    op.create_table(
        'workflow_actions',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('workflow_instance_id', sa.Integer(), sa.ForeignKey('workflow_instances.id', ondelete='SET NULL'), nullable=True),
        sa.Column('action', sa.String(length=128), nullable=False),
        sa.Column('performed_by', sa.Integer(), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('remarks', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )

def downgrade():
    op.drop_table('workflow_actions')
    op.drop_constraint('fk_purchases_workflow_instance', 'purchases', type_='foreignkey')
    op.drop_column('purchases', 'workflow_instance_id')
    op.drop_constraint('fk_bom_variances_workflow_instance', 'bom_variances', type_='foreignkey')
    op.drop_column('bom_variances', 'workflow_instance_id')