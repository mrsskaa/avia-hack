import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .assistant.router import router as assistant_router
from .config import Settings
from .corridors.router import router as corridors_router
from .database import create_database_engine
from .errors import register_error_handlers
from .health import router as health_router
from .ice.router import router as ice_router
from .operations.router import router as operations_router
from .risk.router import router as risk_router
from .window.router import router as window_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = Settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    engine = create_database_engine(settings)
    app.state.engine = engine
    app.state.settings = settings
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(title="Northway API", lifespan=lifespan)
register_error_handlers(app)
app.include_router(health_router)
app.include_router(corridors_router)
app.include_router(operations_router)
app.include_router(risk_router)
app.include_router(ice_router)
app.include_router(window_router)
app.include_router(assistant_router)
