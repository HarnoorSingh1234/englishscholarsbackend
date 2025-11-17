"""update_userrole_enum_to_uppercase

Revision ID: f9f22d276248
Revises: 5ac1a17b2f62
Create Date: 2025-11-16 21:35:26.991033

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f9f22d276248'
down_revision: Union[str, None] = '5ac1a17b2f62'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Step 1: Convert role column to text temporarily
    op.execute("ALTER TABLE users ALTER COLUMN role TYPE text")
    
    # Step 2: Update existing data to uppercase
    op.execute("""
        UPDATE users 
        SET role = UPPER(role)
        WHERE role IS NOT NULL
    """)
    
    # Step 3: Drop the old enum type
    op.execute("DROP TYPE IF EXISTS userrole")
    
    # Step 4: Create new enum with uppercase values
    op.execute("CREATE TYPE userrole AS ENUM ('user', 'student', 'teacher', 'admin')")
    
    # Step 5: Convert role column back to enum type
    op.execute("""
        ALTER TABLE users 
        ALTER COLUMN role TYPE userrole 
        USING role::userrole
    """)


def downgrade() -> None:
    # Step 1: Convert role column to text temporarily
    op.execute("ALTER TABLE users ALTER COLUMN role TYPE text")
    
    # Step 2: Update existing data to lowercase
    op.execute("""
        UPDATE users 
        SET role = LOWER(role)
        WHERE role IS NOT NULL
    """)
    
    # Step 3: Drop the uppercase enum type
    op.execute("DROP TYPE IF EXISTS userrole")
    
    # Step 4: Create enum with lowercase values
    op.execute("CREATE TYPE userrole AS ENUM ('user', 'student', 'teacher', 'admin')")
    
    # Step 5: Convert role column back to enum type
    op.execute("""
        ALTER TABLE users 
        ALTER COLUMN role TYPE userrole 
        USING role::userrole
    """)

