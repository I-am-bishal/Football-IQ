"""at most one active model per variant

Revision ID: 0003
Revises: 0002
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("uq_model_registry_active_variant", "model_registry", ["variant"], unique=True, postgresql_where="is_active")


def downgrade() -> None:
    op.drop_index("uq_model_registry_active_variant", table_name="model_registry")
