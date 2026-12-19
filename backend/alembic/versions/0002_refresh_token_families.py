"""refresh token families

Group refresh tokens by login so that reuse detection revokes one login's chain, not every session.

Revision ID: 0002
Revises: 0001
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add as nullable, backfill, then enforce NOT NULL: works on tables that already hold rows.
    op.add_column("refresh_tokens", sa.Column("family_id", sa.String(length=64), nullable=True))
    # Existing tokens each become their own family (their chains are unknown), which is the safe direction.
    op.execute("UPDATE refresh_tokens SET family_id = jti WHERE family_id IS NULL")
    op.alter_column("refresh_tokens", "family_id", nullable=False)
    op.create_index(op.f("ix_refresh_tokens_family_id"), "refresh_tokens", ["family_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_refresh_tokens_family_id"), table_name="refresh_tokens")
    op.drop_column("refresh_tokens", "family_id")
