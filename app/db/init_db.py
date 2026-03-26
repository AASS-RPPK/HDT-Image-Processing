from __future__ import annotations

from sqlalchemy import inspect

from app.core.config import settings
from app.db.models import Base
from app.db.session import engine


def init_db() -> None:
    # For this slice we keep it simple: create tables on startup.
    # In production you would replace this with migrations (Alembic).
    Base.metadata.create_all(bind=engine)


def is_db_initialized() -> bool:
    inspector = inspect(engine)
    return inspector.has_table("conversion_tasks")

