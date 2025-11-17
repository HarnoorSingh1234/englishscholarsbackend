"""fixed role naming 2

Revision ID: f47ce4a9baac
Revises: 1660e36f8e8f
Create Date: 2025-11-17 21:36:40.027839

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f47ce4a9baac'
down_revision: Union[str, None] = '1660e36f8e8f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
