from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.basic import require_converter_basic_auth
from app.db.session import get_db
from app.db.models import ConversionState
from app.services.conversion_tasks import (
    get_next_pending_task,
    get_task_by_sample_image_id,
    update_conversion_task_state,
)
from app.services.dzi_storage import dzi_descriptor_exists
from app.schemas.converter import ConverterJobPatchRequest

router = APIRouter()


def _normalize_converter_state(raw_state: str) -> str:
    normalized = (raw_state or "").strip().upper()
    aliases = {
        "DONE": ConversionState.READY.value,
        "SUCCESS": ConversionState.READY.value,
        "FAILED": ConversionState.CONVERSION_FAILED.value,
        "FAIL": ConversionState.CONVERSION_FAILED.value,
        "ERROR": ConversionState.CONVERSION_FAILED.value,
    }
    return aliases.get(normalized, normalized)


def _cleanup_group_input(group_id: str) -> None:
    # On conversion failure, remove the uploaded input artifacts from shared volume.
    group_dir = Path("/data/input") / group_id
    if group_dir.exists():
        shutil.rmtree(group_dir, ignore_errors=True)


@router.get("/conversion/job")
def get_conversion_job(
    _: Any = Depends(require_converter_basic_auth),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    task = get_next_pending_task(db)
    if not task:
        return []

    # Reserve task immediately to prevent rapid re-poll loops for the same pending item.
    update_conversion_task_state(
        db,
        sample_image_id=task.sample_image_id,
        state=ConversionState.PROCESSING.value,
        metadata=task.task_metadata,
    )

    return [
        {
            "sampleImageID": str(task.sample_image_id),
            "sampleImageName": task.sample_image_name,
            "sampleImageGroupId": task.sample_image_group_id,
            "sampleImagePath": task.sample_image_path,
            "state": ConversionState.PROCESSING.value,
        }
    ]


@router.patch("/conversion/job/{id}")
def patch_conversion_job(
    id: str,
    body: ConverterJobPatchRequest,
    _: Any = Depends(require_converter_basic_auth),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not id.isdigit():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid sampleImageID")
    sample_image_id = int(id)

    state = _normalize_converter_state(body.state)
    try:
        ConversionState(state)
    except ValueError:
        allowed = [s.value for s in ConversionState]
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid state. Allowed: {allowed}")

    task = get_task_by_sample_image_id(db, sample_image_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    if state == ConversionState.READY.value:
        if not dzi_descriptor_exists(task.sample_image_group_id):
            # Some converter builds report READY even when conversion failed.
            # Convert that into a failure state instead of rejecting the callback.
            state = ConversionState.CONVERSION_FAILED.value

    if state == ConversionState.CONVERSION_FAILED.value:
        _cleanup_group_input(task.sample_image_group_id)

    try:
        update_conversion_task_state(db, sample_image_id=sample_image_id, state=state, metadata=body.metadata)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    return {"success": True}

