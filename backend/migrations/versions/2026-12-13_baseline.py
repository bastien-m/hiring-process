"""baseline

Revision ID: 2df63c95e844
Revises:
Create Date: 2026-12-13 19:18:49.279084

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "2df63c95e844"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
