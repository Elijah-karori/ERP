"""add workflow approval tables

Revision ID: 67e946a92e31
Revises: f3c686f2679c
Create Date: 2025-10-18 16:29:05.433776

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '67e946a92e31'
down_revision: Union[str, Sequence[str], None] = 'f3c686f2679c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    op.create_table(
        'workflow_definitions',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(), nullable=False, unique=True),
        sa.Column('description', sa.Text()),
        sa.Column('model_name', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )

    op.create_table(
        'workflow_stages',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('workflow_id', sa.Integer, sa.ForeignKey('workflow_definitions.id', ondelete='CASCADE')),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('order_index', sa.Integer(), nullable=False),
        sa.Column('required_role', sa.String(), nullable=False),
        sa.Column('next_stage_id', sa.Integer, sa.ForeignKey('workflow_stages.id', ondelete='SET NULL')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )

    op.create_table(
        'workflow_instances',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('workflow_id', sa.Integer, sa.ForeignKey('workflow_definitions.id', ondelete='CASCADE')),
        sa.Column('related_model', sa.String(), nullable=False),
        sa.Column('related_id', sa.Integer(), nullable=False),
        sa.Column('current_stage_id', sa.Integer, sa.ForeignKey('workflow_stages.id', ondelete='SET NULL')),
        sa.Column('status', sa.Enum('pending', 'approved', 'rejected', 'completed', name='workflowstatus'), nullable=False, server_default='pending'),
        sa.Column('initiated_by', sa.Integer, sa.ForeignKey('users.id')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), onupdate=sa.func.now())
    )

    op.create_table(
        'workflow_actions',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('instance_id', sa.Integer, sa.ForeignKey('workflow_instances.id', ondelete='CASCADE')),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id')),
        sa.Column('action', sa.Enum('approve', 'reject', 'comment', name='workflowactiontype'), nullable=False),
        sa.Column('comment', sa.Text()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )
def downgrade():
    pass