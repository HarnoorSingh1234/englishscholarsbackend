"""remove_audio_fields_add_homepage_contact_models

Revision ID: ea491c082e67
Revises: f9f22d276248
Create Date: 2025-11-17 00:37:13.566184

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ea491c082e67'
down_revision: Union[str, None] = 'f9f22d276248'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Remove audio fields from passages table
    op.drop_column('passages', 'audio_url')
    op.drop_column('passages', 'audio_duration_seconds')
    
    # Create homepage_results table
    op.create_table(
        'homepage_results',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('attempt_id', sa.UUID(), nullable=False),
        sa.Column('display_order', sa.Integer(), nullable=True),
        sa.Column('custom_title', sa.String(length=255), nullable=True),
        sa.Column('custom_description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('added_by', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['added_by'], ['users.id'], ),
        sa.ForeignKeyConstraint(['attempt_id'], ['test_attempts.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('attempt_id')
    )
    op.create_index(op.f('ix_homepage_results_attempt_id'), 'homepage_results', ['attempt_id'], unique=False)
    op.create_index(op.f('ix_homepage_results_display_order'), 'homepage_results', ['display_order'], unique=False)
    op.create_index(op.f('ix_homepage_results_is_active'), 'homepage_results', ['is_active'], unique=False)
    
    # Create contact_form_submissions table
    op.create_table(
        'contact_form_submissions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('full_name', sa.String(length=255), nullable=False),
        sa.Column('phone_number', sa.String(length=50), nullable=False),
        sa.Column('email', sa.String(length=320), nullable=False),
        sa.Column('preferred_course', sa.String(length=255), nullable=False),
        sa.Column('is_contacted', sa.Boolean(), nullable=True),
        sa.Column('contacted_by', sa.UUID(), nullable=True),
        sa.Column('contacted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['contacted_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_contact_form_submissions_created_at'), 'contact_form_submissions', ['created_at'], unique=False)
    op.create_index(op.f('ix_contact_form_submissions_email'), 'contact_form_submissions', ['email'], unique=False)
    op.create_index(op.f('ix_contact_form_submissions_full_name'), 'contact_form_submissions', ['full_name'], unique=False)
    op.create_index(op.f('ix_contact_form_submissions_is_contacted'), 'contact_form_submissions', ['is_contacted'], unique=False)
    op.create_index(op.f('ix_contact_form_submissions_preferred_course'), 'contact_form_submissions', ['preferred_course'], unique=False)


def downgrade() -> None:
    # Drop new tables
    op.drop_index(op.f('ix_contact_form_submissions_preferred_course'), table_name='contact_form_submissions')
    op.drop_index(op.f('ix_contact_form_submissions_is_contacted'), table_name='contact_form_submissions')
    op.drop_index(op.f('ix_contact_form_submissions_full_name'), table_name='contact_form_submissions')
    op.drop_index(op.f('ix_contact_form_submissions_email'), table_name='contact_form_submissions')
    op.drop_index(op.f('ix_contact_form_submissions_created_at'), table_name='contact_form_submissions')
    op.drop_table('contact_form_submissions')
    
    op.drop_index(op.f('ix_homepage_results_is_active'), table_name='homepage_results')
    op.drop_index(op.f('ix_homepage_results_display_order'), table_name='homepage_results')
    op.drop_index(op.f('ix_homepage_results_attempt_id'), table_name='homepage_results')
    op.drop_table('homepage_results')
    
    # Restore audio fields to passages table
    op.add_column('passages', sa.Column('audio_duration_seconds', sa.Integer(), nullable=True))
    op.add_column('passages', sa.Column('audio_url', sa.String(length=1000), nullable=True))
