"""Create the corridor catalog.

Revision ID: 0001_corridor_catalog
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001_corridor_catalog"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "catalog_sources",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("publisher", sa.Text, nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("document_date", sa.Date),
    )
    op.create_table(
        "corridors",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("source_id", sa.String(64), sa.ForeignKey("catalog_sources.id"), nullable=False),
    )
    op.create_table(
        "corridor_nodes",
        sa.Column("corridor_id", sa.String(64), sa.ForeignKey("corridors.id"), primary_key=True),
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("position", sa.SmallInteger, nullable=False),
        sa.Column("source_id", sa.String(64), sa.ForeignKey("catalog_sources.id"), nullable=False),
        sa.UniqueConstraint("corridor_id", "position"),
    )
    op.create_table(
        "corridor_segments",
        sa.Column("corridor_id", sa.String(64), primary_key=True),
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("from_node_id", sa.String(64), nullable=False),
        sa.Column("to_node_id", sa.String(64), nullable=False),
        sa.Column("position", sa.SmallInteger, nullable=False),
        sa.Column("waterway", sa.Text, nullable=False),
        sa.Column("length_km", sa.Integer),
        sa.Column("source_id", sa.String(64), sa.ForeignKey("catalog_sources.id"), nullable=False),
        sa.ForeignKeyConstraint(
            ["corridor_id", "from_node_id"], ["corridor_nodes.corridor_id", "corridor_nodes.id"]
        ),
        sa.ForeignKeyConstraint(
            ["corridor_id", "to_node_id"], ["corridor_nodes.corridor_id", "corridor_nodes.id"]
        ),
        sa.UniqueConstraint("corridor_id", "position"),
        sa.CheckConstraint("length_km > 0", name="ck_corridor_segments_positive_length"),
    )
    op.create_table(
        "navigation_records",
        sa.Column("corridor_id", sa.String(64), primary_key=True),
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("segment_id", sa.String(64), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("starts_on", sa.Date, nullable=False),
        sa.Column("ends_on", sa.Date),
        sa.Column("depth_cm", sa.Integer),
        sa.Column("max_draft_cm", sa.Integer),
        sa.Column("note", sa.Text, nullable=False),
        sa.Column("source_id", sa.String(64), sa.ForeignKey("catalog_sources.id"), nullable=False),
        sa.Column("source_reference", sa.Text, nullable=False),
        sa.ForeignKeyConstraint(
            ["corridor_id", "segment_id"], ["corridor_segments.corridor_id", "corridor_segments.id"]
        ),
        sa.CheckConstraint("ends_on >= starts_on", name="ck_navigation_record_dates"),
        sa.CheckConstraint(
            """
            (kind = 'planned_channel_depth' AND depth_cm IS NOT NULL AND depth_cm > 0
             AND max_draft_cm IS NULL)
            OR (kind = 'draft_restriction' AND depth_cm IS NULL
                AND (max_draft_cm IS NULL OR max_draft_cm > 0))
            OR (kind = 'navigation_marking_closed' AND depth_cm IS NULL AND max_draft_cm IS NULL)
            """,
            name="ck_navigation_record_kind_values",
        ),
    )


def downgrade() -> None:
    op.drop_table("navigation_records")
    op.drop_table("corridor_segments")
    op.drop_table("corridor_nodes")
    op.drop_table("corridors")
    op.drop_table("catalog_sources")
