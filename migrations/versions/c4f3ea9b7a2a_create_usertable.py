"""create usertable

Revision ID: c4f3ea9b7a2a
Revises: b218f5631e50
Create Date: 2025-11-16 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'c4f3ea9b7a2a'
down_revision = 'b218f5631e50'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'usertable',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False, unique=True),
        sa.Column('first_name', sa.String(length=255), nullable=True),
        sa.Column('last_name', sa.String(length=255), nullable=True),
        sa.Column('display_name', sa.String(length=255), nullable=True),
        sa.Column('address_line1', sa.String(length=512), nullable=True),
        sa.Column('address_line2', sa.String(length=512), nullable=True),
        sa.Column('city', sa.String(length=255), nullable=True),
        sa.Column('state', sa.String(length=255), nullable=True),
        sa.Column('country', sa.String(length=255), nullable=True),
        sa.Column('postal_code', sa.String(length=50), nullable=True),
        sa.Column('phone_number', sa.String(length=50), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('avatar_key', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
    )
    op.create_index('ix_usertable_user_id', 'usertable', ['user_id'], unique=True)


def downgrade() -> None:
    op.drop_index('ix_usertable_user_id', table_name='usertable')
    op.drop_table('usertable')
