import json
from datetime import date
from pathlib import Path

from sqlalchemy import Connection, Date, Table
from sqlalchemy.dialects.postgresql import insert

from ..config import Settings
from ..database import create_database_engine
from .models import corridors, navigation_records, nodes, segments, sources

CATALOG_PATH = Path(__file__).with_name("data") / "yana-2026.json"


def upsert_catalog_rows(connection: Connection, table: Table, rows: list[dict]) -> None:
    date_fields = {column.name for column in table.columns if isinstance(column.type, Date)}
    for row in rows:
        for field in date_fields.intersection(row):
            if row[field] is not None:
                row[field] = date.fromisoformat(row[field])

    statement = insert(table).values(rows)
    connection.execute(
        statement.on_conflict_do_update(
            index_elements=list(table.primary_key.columns),
            set_={
                column.name: statement.excluded[column.name]
                for column in table.columns
                if not column.primary_key
            },
        )
    )


def load_catalog() -> None:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    engine = create_database_engine(Settings())
    try:
        with engine.begin() as connection:
            for key, table in (
                ("sources", sources),
                ("corridors", corridors),
                ("nodes", nodes),
                ("segments", segments),
                ("navigation_records", navigation_records),
            ):
                upsert_catalog_rows(connection, table, catalog[key])
    finally:
        engine.dispose()

    print(f"Imported Yana catalog with {len(catalog['navigation_records'])} navigation records")


if __name__ == "__main__":
    load_catalog()
