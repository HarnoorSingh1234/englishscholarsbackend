"""fixed role naming

Revision ID: 1660e36f8e8f
Revises: 069f8af7bf78
Create Date: 2025-11-17 21:33:40.673185

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '1660e36f8e8f'
down_revision: Union[str, None] = '069f8af7bf78'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
