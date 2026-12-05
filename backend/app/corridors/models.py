import sqlalchemy as sa

metadata = sa.MetaData()

sources = sa.Table(
    "catalog_sources",
    metadata,
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("publisher", sa.Text, nullable=False),
    sa.Column("title", sa.Text, nullable=False),
    sa.Column("url", sa.Text, nullable=False),
    sa.Column("document_date", sa.Date),
)

corridors = sa.Table(
    "corridors",
    metadata,
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("name", sa.Text, nullable=False),
    sa.Column("source_id", sa.ForeignKey(sources.c.id), nullable=False),
)

nodes = sa.Table(
    "corridor_nodes",
    metadata,
    sa.Column("corridor_id", sa.ForeignKey(corridors.c.id), primary_key=True),
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("name", sa.Text, nullable=False),
    sa.Column("position", sa.SmallInteger, nullable=False),
    sa.Column("source_id", sa.ForeignKey(sources.c.id), nullable=False),
    sa.UniqueConstraint("corridor_id", "position"),
)

segments = sa.Table(
    "corridor_segments",
    metadata,
    sa.Column("corridor_id", sa.String(64), primary_key=True),
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("from_node_id", sa.String(64), nullable=False),
    sa.Column("to_node_id", sa.String(64), nullable=False),
    sa.Column("position", sa.SmallInteger, nullable=False),
    sa.Column("waterway", sa.Text, nullable=False),
    sa.Column("length_km", sa.Integer),
    sa.Column("source_id", sa.ForeignKey(sources.c.id), nullable=False),
    sa.ForeignKeyConstraint(
        ["corridor_id", "from_node_id"], [nodes.c.corridor_id, nodes.c.id]
    ),
    sa.ForeignKeyConstraint(
        ["corridor_id", "to_node_id"], [nodes.c.corridor_id, nodes.c.id]
    ),
    sa.UniqueConstraint("corridor_id", "position"),
    sa.CheckConstraint("length_km > 0", name="ck_corridor_segments_positive_length"),
)

navigation_records = sa.Table(
    "navigation_records",
    metadata,
    sa.Column("corridor_id", sa.String(64), primary_key=True),
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("segment_id", sa.String(64), nullable=False),
    sa.Column("kind", sa.String(32), nullable=False),
    sa.Column("starts_on", sa.Date, nullable=False),
    sa.Column("ends_on", sa.Date),
    sa.Column("depth_cm", sa.Integer),
    sa.Column("max_draft_cm", sa.Integer),
    sa.Column("note", sa.Text, nullable=False),
    sa.Column("source_id", sa.ForeignKey(sources.c.id), nullable=False),
    sa.Column("source_reference", sa.Text, nullable=False),
    sa.ForeignKeyConstraint(
        ["corridor_id", "segment_id"], [segments.c.corridor_id, segments.c.id]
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
