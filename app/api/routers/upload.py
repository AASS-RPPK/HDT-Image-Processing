from __future__ import annotations

import zipfile
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.auth.bearer import require_bearer_user_id
from app.core.config import settings
from app.db.session import get_db
from app.services.conversion_tasks import create_conversion_task, get_task_by_sample_image_id, new_sample_image_id
from app.services.upload_storage import (
    ensure_group_dir_exists,
    find_unique_group_id,
    generate_stored_filename,
    group_id_base_from_original_filename,
    stream_upload_to_disk_async,
    validate_extension,
)
from app.services.zip_extract import extract_zip_and_find_medical_or_dzi

router = APIRouter()


@router.post("/api/upload")
async def upload_image(
    image: UploadFile = File(...),
    groupId: str | None = Form(default=None),
    imageId: str | None = Form(default=None),
    user_id: str = Depends(require_bearer_user_id),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    del groupId  # This simplified service derives its own groupId.

    if not image.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing upload filename")

    original_filename = image.filename
    suffix = validate_extension(original_filename)
    is_zip = suffix == ".zip"

    group_id_base = group_id_base_from_original_filename(original_filename)
    if not group_id_base:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid groupId base")

    group_id = find_unique_group_id(group_id_base)
    group_dir = ensure_group_dir_exists(group_id)

    stored_filename = generate_stored_filename(original_filename, suffix)
    stored_path = group_dir / stored_filename

    try:
        size_bytes = await stream_upload_to_disk_async(
            image, stored_path, max_bytes=settings.MAX_UPLOAD_SIZE_BYTES
        )
    except ValueError as e:
        if str(e) == "UPLOAD_TOO_LARGE":
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Upload too large")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # Determine how to interpret the uploaded content.
    actual_image_name: str
    actual_image_path: str
    task_state: str

    try:
        if is_zip:
            found_entry, file_type = extract_zip_and_find_medical_or_dzi(stored_path, group_dir)
            if file_type == "dzi":
                actual_image_name = found_entry or "dzi.dzi"
                actual_image_path = str((group_dir / actual_image_name).resolve())
                task_state = "READY"
            elif file_type == "vsi":
                actual_image_name = found_entry or stored_filename
                actual_image_path = str((group_dir / actual_image_name).resolve())
                task_state = "PENDING"
            else:
                # No recognizable DZI or medical file in ZIP: treat ZIP itself as the input.
                actual_image_name = stored_filename
                actual_image_path = str(stored_path.resolve())
                task_state = "PENDING"

        elif suffix in {".vsi", ".mrxs"}:
            # These formats are treated as zip-based wrappers in the reference repo.
            try:
                found_entry, file_type = extract_zip_and_find_medical_or_dzi(stored_path, group_dir)
                if file_type == "vsi":
                    actual_image_name = found_entry or stored_filename
                    actual_image_path = str((group_dir / actual_image_name).resolve())
                    task_state = "PENDING"
                else:
                    actual_image_name = stored_filename
                    actual_image_path = str(stored_path.resolve())
                    task_state = "PENDING"
            except zipfile.BadZipFile:
                actual_image_name = stored_filename
                actual_image_path = str(stored_path.resolve())
                task_state = "PENDING"

        else:
            # Direct medical file.
            actual_image_name = stored_filename
            actual_image_path = str(stored_path.resolve())
            task_state = "PENDING"

        sample_image_id = new_sample_image_id()
        # Extremely unlikely collision; retry until unique.
        while get_task_by_sample_image_id(db, sample_image_id) is not None:  # pragma: no cover
            sample_image_id += 1

        task = create_conversion_task(
            db,
            sample_image_id=sample_image_id,
            sample_image_name=actual_image_name,
            sample_image_group_id=group_id,
            sample_image_path=actual_image_path,
            state=task_state,
            user_id=user_id,
            image_id=imageId,
            metadata=None,
        )
    except Exception:
        # If something goes wrong during ingestion/task creation, propagate a clean error.
        # (Disk artifacts may remain, but DB won't contain a broken task.)
        raise

    return {
        "success": True,
        "task": {
            "id": task.id,
            "sampleImageID": str(task.sample_image_id),
            "sampleImageName": task.sample_image_name,
            "sampleImageGroupId": task.sample_image_group_id,
            "sampleImagePath": task.sample_image_path,
            "state": task.state,
        },
        "file": {
            "originalName": original_filename,
            "filename": stored_filename,
            "actualImageName": actual_image_name,
            "size": size_bytes,
            "path": str(stored_path.resolve()),
            "isZip": bool(is_zip),
        },
    }

