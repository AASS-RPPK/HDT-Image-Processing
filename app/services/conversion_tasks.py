from __future__ import annotations

import time
from collections.abc import Mapping
from typing import Any

from sqlalchemy import asc, select
from sqlalchemy.orm import Session

from app.db.models import ConversionState, ConversionTask


def _validate_state(state: str) -> ConversionState:
    try:
        return ConversionState(state)
    except ValueError as e:
        allowed = [s.value for s in ConversionState]
        raise ValueError(f"Invalid state '{state}'. Allowed: {allowed}") from e


def new_sample_image_id() -> int:
    # Node repo uses Date.now()-style bigint.
    return int(time.time() * 1000)


def create_conversion_task(
    db: Session,
    *,
    sample_image_id: int,
    sample_image_name: str,
    sample_image_group_id: str,
    sample_image_path: str,
    state: str,
    user_id: str,
    image_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> ConversionTask:
    _validate_state(state)
    task = ConversionTask(
        sample_image_id=sample_image_id,
        sample_image_name=sample_image_name,
        sample_image_group_id=sample_image_group_id,
        sample_image_path=sample_image_path,
        state=state,
        task_metadata=metadata,
        user_id=user_id,
        image_id=image_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_next_pending_task(db: Session) -> ConversionTask | None:
    stmt = (
        select(ConversionTask)
        .where(ConversionTask.state == ConversionState.PENDING.value)
        .order_by(asc(ConversionTask.created_at))
        .limit(1)
    )
    return db.execute(stmt).scalars().first()


def get_task_by_sample_image_id(db: Session, sample_image_id: int) -> ConversionTask | None:
    stmt = select(ConversionTask).where(ConversionTask.sample_image_id == sample_image_id).limit(1)
    return db.execute(stmt).scalars().first()


def update_conversion_task_state(
    db: Session,
    *,
    sample_image_id: int,
    state: str,
    metadata: dict[str, Any] | None = None,
) -> ConversionTask:
    _validate_state(state)
    task = get_task_by_sample_image_id(db, sample_image_id)
    if not task:
        raise LookupError("Task not found")

    task.state = state
    # Contract: if metadata omitted, store null.
    task.task_metadata = metadata
    db.commit()
    db.refresh(task)
    return task

