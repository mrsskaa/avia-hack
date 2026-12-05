from alembic import context

from app.config import Settings
from app.corridors.models import metadata
from app.operations import models as _operations_models  # noqa: F401  регистрирует таблицы
from app.database import create_database_engine


def migrate() -> None:
    settings = Settings()
    if context.is_offline_mode():
        context.configure(
            url=settings.database_url,
            target_metadata=metadata,
            literal_binds=True,
        )
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_database_engine(settings)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


migrate()
