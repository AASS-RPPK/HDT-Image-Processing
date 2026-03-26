from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ConversionState(str, enum.Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    READY = "READY"
    CONVERSION_FAILED = "CONVERSION_FAILED"


class ConversionTask(Base):
    __tablename__ = "conversion_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    sample_image_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True, nullable=False)

    sample_image_name: Mapped[str] = mapped_column(Text, nullable=False)
    sample_image_group_id: Mapped[str] = mapped_column(Text, nullable=False)
    sample_image_path: Mapped[str] = mapped_column(Text, nullable=False)

    state: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    # NOTE: `metadata` is a reserved attribute name in SQLAlchemy's Declarative API.
    # Keep the DB column name as `metadata` for API compatibility.
    task_metadata: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB, nullable=True)

    user_id: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    image_id: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

