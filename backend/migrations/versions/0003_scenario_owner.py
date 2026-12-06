"""Scope scenario mutations to the browser that saved the variant."""
from alembic import op
import sqlalchemy as sa

revision = "0003_scenario_owner"
down_revision = "0002_operations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("scenarios", sa.Column("owner_hash", sa.String(64)))
    op.drop_constraint("uq_scenarios_calculation_variant", "scenarios", type_="unique")
    op.create_unique_constraint("uq_scenarios_owner_variant", "scenarios", ["owner_hash", "calculation_id", "variant_id"])


def downgrade() -> None:
    # PostgreSQL rejects this change atomically if several owners saved the same variant.
    op.create_unique_constraint("uq_scenarios_calculation_variant", "scenarios", ["calculation_id", "variant_id"])
    op.drop_constraint("uq_scenarios_owner_variant", "scenarios", type_="unique")
    op.drop_column("scenarios", "owner_hash")
