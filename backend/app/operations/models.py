import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

from ..corridors.models import metadata

# Оперативные данные коридора. Единицы указаны в именах колонок: _cm, _t, _km, _rub, _on (дата ISO),
# _at (время с часовым поясом). assumption = true — значение придумано для демо.

op_parameters = sa.Table(
    "op_parameters",
    metadata,
    sa.Column("corridor_id", sa.String(64), sa.ForeignKey("corridors.id"), primary_key=True),
    sa.Column("key", sa.String(64), primary_key=True),
    sa.Column("value", sa.Float, nullable=False),
    sa.Column("unit", sa.String(16), nullable=False),
    sa.Column("assumption", sa.Boolean, nullable=False),
    sa.Column("note", sa.Text, nullable=False, server_default=""),
)

op_nodes = sa.Table(
    "op_nodes",
    metadata,
    sa.Column("corridor_id", sa.String(64), sa.ForeignKey("corridors.id"), primary_key=True),
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("name", sa.Text, nullable=False),
    sa.Column("kind", sa.String(16), nullable=False),
    sa.Column("lat", sa.Float, nullable=False),
    sa.Column("lng", sa.Float, nullable=False),
    sa.Column("catalog_node_id", sa.String(64)),
    sa.Column("show", sa.Boolean, nullable=False),
    sa.Column("label_left", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("assumption", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.CheckConstraint("lat BETWEEN -90 AND 90 AND lng BETWEEN -180 AND 180", name="ck_op_nodes_latlng"),
)

op_legs = sa.Table(
    "op_legs",
    metadata,
    sa.Column("corridor_id", sa.String(64), sa.ForeignKey("corridors.id"), primary_key=True),
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("name", sa.Text, nullable=False),
    sa.Column("from_node_id", sa.String(64), nullable=False),
    sa.Column("to_node_id", sa.String(64), nullable=False),
    sa.Column("mode", sa.String(16), nullable=False),
    sa.Column("catalog_segment_ids", ARRAY(sa.String(64)), nullable=False),
    sa.Column("length_km", sa.Float),
    sa.Column("length_assumption", sa.Boolean, nullable=False),
    sa.Column("depth_checked", sa.Boolean, nullable=False),
    sa.Column("open_from", sa.Date),
    sa.Column("open_to", sa.Date),
    sa.Column("geometry", JSONB, nullable=False),
    sa.Column("position", sa.SmallInteger, nullable=False),
    sa.Column("assumption", sa.Boolean, nullable=False),
    sa.Column("note", sa.Text, nullable=False, server_default=""),
    sa.ForeignKeyConstraint(["corridor_id", "from_node_id"], ["op_nodes.corridor_id", "op_nodes.id"]),
    sa.ForeignKeyConstraint(["corridor_id", "to_node_id"], ["op_nodes.corridor_id", "op_nodes.id"]),
    sa.CheckConstraint("mode IN ('river', 'sea', 'winter_road', 'air')", name="ck_op_legs_mode"),
)

vessels = sa.Table(
    "vessels",
    metadata,
    sa.Column("corridor_id", sa.String(64), sa.ForeignKey("corridors.id"), primary_key=True),
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("name", sa.Text, nullable=False),
    sa.Column("kind", sa.String(32), nullable=False),
    sa.Column("cargo_kinds", ARRAY(sa.String(32)), nullable=False),
    sa.Column("capacity_t", sa.Float, nullable=False),
    sa.Column("draft_empty_cm", sa.Float),
    sa.Column("draft_full_cm", sa.Float),
    sa.Column("speed_km_day", sa.Float, nullable=False),
    sa.Column("day_rate_rub", sa.Float),
    sa.Column("rate_rub_t_km", sa.Float),
    sa.Column("leg_ids", ARRAY(sa.String(64)), nullable=False),
    sa.Column("base_node_id", sa.String(64)),
    sa.Column("assumption", sa.Boolean, nullable=False),
    sa.CheckConstraint("capacity_t > 0 AND speed_km_day > 0", name="ck_vessels_positive"),
)

vessel_bookings = sa.Table(
    "vessel_bookings",
    metadata,
    sa.Column("corridor_id", sa.String(64), primary_key=True),
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("vessel_id", sa.String(64), nullable=False),
    sa.Column("shipment_id", sa.String(32), nullable=False),
    sa.Column("starts_on", sa.Date, nullable=False),
    sa.Column("ends_on", sa.Date, nullable=False),
    sa.ForeignKeyConstraint(["corridor_id", "vessel_id"], ["vessels.corridor_id", "vessels.id"]),
)

shipments = sa.Table(
    "shipments",
    metadata,
    sa.Column("id", sa.String(32), primary_key=True),
    sa.Column("corridor_id", sa.String(64), sa.ForeignKey("corridors.id"), nullable=False),
    sa.Column("cargo", sa.Text, nullable=False),
    sa.Column("cargo_group", sa.Text, nullable=False),
    sa.Column("cargo_kind", sa.String(32), nullable=False),
    sa.Column("category", sa.SmallInteger, nullable=False),
    sa.Column("consignee", sa.Text, nullable=False),
    sa.Column("volume_t", sa.Float, nullable=False),
    sa.Column("origin_node_id", sa.String(64), nullable=False),
    sa.Column("destination_node_id", sa.String(64), nullable=False),
    sa.Column("due_on", sa.Date, nullable=False),
    sa.Column("note", sa.Text, nullable=False, server_default=""),
    sa.CheckConstraint("category BETWEEN 1 AND 3", name="ck_shipments_category"),
)

shipment_plan_steps = sa.Table(
    "shipment_plan_steps",
    metadata,
    sa.Column("shipment_id", sa.String(32), sa.ForeignKey("shipments.id"), primary_key=True),
    sa.Column("position", sa.SmallInteger, primary_key=True),
    sa.Column("leg_id", sa.String(64), nullable=False),
    sa.Column("vessel_id", sa.String(64)),
    sa.Column("depart_on", sa.Date),
)

shipment_events = sa.Table(
    "shipment_events",
    metadata,
    sa.Column("shipment_id", sa.String(32), sa.ForeignKey("shipments.id"), primary_key=True),
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("kind", sa.String(32), nullable=False),
    sa.Column("leg_id", sa.String(64)),
    sa.Column("node_id", sa.String(64)),
    sa.Column("vessel_id", sa.String(64)),
    sa.Column("tonnes", sa.Float),
    sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("known_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("until_on", sa.Date),
    sa.Column("note", sa.Text, nullable=False, server_default=""),
    sa.CheckConstraint("known_at >= occurred_at", name="ck_shipment_events_known_after"),
)

forecast_series = sa.Table(
    "forecast_series",
    metadata,
    sa.Column("corridor_id", sa.String(64), primary_key=True),
    sa.Column("segment_id", sa.String(64), primary_key=True),
    sa.Column("metric", sa.String(32), nullable=False),
    sa.Column("unit", sa.String(16), nullable=False),
    sa.Column("params", JSONB, nullable=False),
    sa.Column("assumption", sa.Boolean, nullable=False),
    sa.Column("note", sa.Text, nullable=False, server_default=""),
)

calculations = sa.Table(
    "calculations",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("corridor_id", sa.String(64), nullable=False),
    sa.Column("shipment_id", sa.String(32), nullable=False),
    sa.Column("as_of", sa.Date, nullable=False),
    sa.Column("decision_at", sa.DateTime(timezone=True), nullable=False),
    sa.Column("algorithm_version", sa.String(32), nullable=False),
    sa.Column("input_hash", sa.String(64), nullable=False, unique=True),
    sa.Column("input_snapshot", JSONB, nullable=False),
    sa.Column("result", JSONB, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
)

calculation_variants = sa.Table(
    "calculation_variants",
    metadata,
    sa.Column("calculation_id", sa.String(36), sa.ForeignKey("calculations.id"), primary_key=True),
    sa.Column("id", sa.String(64), primary_key=True),
    sa.Column("position", sa.SmallInteger, nullable=False),
    sa.Column("payload", JSONB, nullable=False),
)

scenarios = sa.Table(
    "scenarios",
    metadata,
    sa.Column("id", sa.String(36), primary_key=True),
    sa.Column("calculation_id", sa.String(36), nullable=False),
    sa.Column("variant_id", sa.String(64), nullable=False),
    sa.Column("shipment_id", sa.String(32), nullable=False),
    sa.Column("name", sa.Text, nullable=False),
    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    sa.ForeignKeyConstraint(
        ["calculation_id", "variant_id"], [calculation_variants.c.calculation_id, calculation_variants.c.id]
    ),
    sa.Column("owner_hash", sa.String(64)),
    sa.UniqueConstraint("owner_hash", "calculation_id", "variant_id", name="uq_scenarios_owner_variant"),
)
