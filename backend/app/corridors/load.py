import json
from datetime import date
from pathlib import Path

from sqlalchemy import Connection, Date, Table
from sqlalchemy.dialects.postgresql import insert

from ..config import Settings
from ..database import create_database_engine
from .models import corridors, navigation_records, nodes, segments, sources

CATALOG_DIR = Path(__file__).with_name("data")
CATALOG_PATHS = (CATALOG_DIR / "yana-2026.json", CATALOG_DIR / "krasnoyarsk-2026.json")


def upsert_catalog_rows(connection: Connection, table: Table, rows: list[dict]) -> None:
    if not rows:
        return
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
    catalogs = [json.loads(path.read_text(encoding="utf-8")) for path in CATALOG_PATHS]
    engine = create_database_engine(Settings())
    try:
        with engine.begin() as connection:
            for catalog in catalogs:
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

    total = sum(len(catalog["navigation_records"]) for catalog in catalogs)
    print(f"Imported {len(catalogs)} catalogs with {total} navigation records")


if __name__ == "__main__":
    load_catalog()
