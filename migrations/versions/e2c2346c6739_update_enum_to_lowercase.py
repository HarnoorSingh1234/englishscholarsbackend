"""update_enum_to_lowercase

Revision ID: e2c2346c6739
Revises: b2e09543d15b
Create Date: 2025-11-17 23:33:13.891367

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e2c2346c6739'
down_revision: Union[str, None] = 'b2e09543d15b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Rename old enum
    op.execute("ALTER TYPE userrole RENAME TO userrole_old")
    
    # Create new enum with lowercase values
    op.execute("CREATE TYPE userrole AS ENUM ('user', 'student', 'teacher', 'admin')")
    
    # Update column to use new enum, converting uppercase to lowercase
    op.execute("""
        ALTER TABLE users 
        ALTER COLUMN role TYPE userrole 
        USING (
            CASE role::text
                WHEN 'USER' THEN 'user'
                WHEN 'STUDENT' THEN 'student'
                WHEN 'TEACHER' THEN 'teacher'
                WHEN 'ADMIN' THEN 'admin'
                ELSE role::text
            END
        )::userrole
    """)
    
    # Drop old enum
    op.execute("DROP TYPE userrole_old")


def downgrade() -> None:
    # Rename current enum
    op.execute("ALTER TYPE userrole RENAME TO userrole_old")
    
    # Create uppercase enum
    op.execute("CREATE TYPE userrole AS ENUM ('USER', 'STUDENT', 'TEACHER', 'ADMIN')")
    
    # Update column to use uppercase enum
    op.execute("""
        ALTER TABLE users 
        ALTER COLUMN role TYPE userrole 
        USING (
            CASE role::text
                WHEN 'user' THEN 'USER'
                WHEN 'student' THEN 'STUDENT'
                WHEN 'teacher' THEN 'TEACHER'
                WHEN 'admin' THEN 'ADMIN'
                ELSE role::text
            END
        )::userrole
    """)
    
    # Drop lowercase enum
    op.execute("DROP TYPE userrole_old")
