"""Database session and startup initialization.

Tables are created at API startup (create_all is idempotent), with a short
retry loop because postgis may still be booting when the api container starts.
If no database is reachable the API still serves — the routing/geocoding
stories don't need it, and tests mock the store layer entirely.
"""
import logging
import time

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db() -> bool:
    from . import models  # noqa: F401  (register tables on Base.metadata)

    for attempt in range(settings.db_init_retries + 1):
        try:
            Base.metadata.create_all(engine)
            logger.info("Database tables ready.")
            return True
        except Exception as exc:
            if attempt == settings.db_init_retries:
                logger.warning("Database unavailable after retries: %s", exc)
                return False
            time.sleep(1)
    return False
