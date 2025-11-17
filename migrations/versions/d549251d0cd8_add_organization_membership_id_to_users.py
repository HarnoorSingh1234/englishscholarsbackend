"""add_organization_membership_id_to_users

Revision ID: d549251d0cd8
Revises: ea491c082e67
Create Date: 2025-11-17 13:03:11.912838

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd549251d0cd8'
down_revision: Union[str, None] = 'ea491c082e67'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add organization_membership_id column to users table
    op.add_column('users', sa.Column('organization_membership_id', sa.String(length=255), nullable=True))
    op.create_index(op.f('ix_users_organization_membership_id'), 'users', ['organization_membership_id'], unique=False)


def downgrade() -> None:
    # Remove organization_membership_id column from users table
    op.drop_index(op.f('ix_users_organization_membership_id'), table_name='users')
    op.drop_column('users', 'organization_membership_id')
