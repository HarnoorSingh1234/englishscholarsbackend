"""remove_organization_membership_id_from_users

Revision ID: 069f8af7bf78
Revises: d549251d0cd8
Create Date: 2025-11-17 13:09:15.363844

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '069f8af7bf78'
down_revision: Union[str, None] = 'd549251d0cd8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Remove organization_membership_id column from users table
    op.drop_index(op.f('ix_users_organization_membership_id'), table_name='users')
    op.drop_column('users', 'organization_membership_id')


def downgrade() -> None:
    # Re-add organization_membership_id column to users table
    op.add_column('users', sa.Column('organization_membership_id', sa.String(length=255), nullable=True))
    op.create_index(op.f('ix_users_organization_membership_id'), 'users', ['organization_membership_id'], unique=False)
