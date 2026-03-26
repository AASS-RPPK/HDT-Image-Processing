from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.bearer import require_bearer_user_id
from app.db.session import get_db
from app.services.conversion_tasks import get_task_by_sample_image_id
from app.services.dzi_storage import dzi_descriptor_exists

router = APIRouter()


@router.get("/api/conversion/{sampleImageID}")
def get_conversion_status(
    sampleImageID: str,
    user_id: str = Depends(require_bearer_user_id),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not sampleImageID.isdigit():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid sampleImageID")

    sample_image_id = int(sampleImageID)
    task = get_task_by_sample_image_id(db, sample_image_id)
    if not task or task.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    return {
        "sampleImageID": str(task.sample_image_id),
        "state": task.state,
        "metadata": task.task_metadata,
        "sampleImageGroupId": task.sample_image_group_id,
        "dziAvailable": dzi_descriptor_exists(task.sample_image_group_id),
    }

