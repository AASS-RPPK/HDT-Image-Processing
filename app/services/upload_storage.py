from __future__ import annotations

import os
import random
import string
from pathlib import Path

from app.core.config import settings


ALLOWED_UPLOAD_EXTS = {".vsi", ".bif", ".mrxs", ".ndpi", ".tif", ".tiff", ".zip"}


def _data_root() -> Path:
    return Path(settings.DATA_PATH).resolve()


def validate_extension(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_UPLOAD_EXTS:
        raise ValueError(f"Unsupported file extension: {suffix}")
    return suffix


def group_id_base_from_original_filename(original_filename: str) -> str:
    p = Path(original_filename)
    # basename without extension
    return p.stem


def find_unique_group_id(group_id_base: str) -> str:
    root = _data_root()
    candidate = group_id_base
    idx = 1
    while (root / candidate).exists():
        candidate = f"{group_id_base}_{idx}"
        idx += 1
    return candidate


def random_short_id(length: int = 8) -> str:
    alphabet = string.ascii_lowercase + string.digits
    return "".join(random.choice(alphabet) for _ in range(length))


def generate_stored_filename(original_filename: str, stored_extension: str) -> str:
    base = Path(original_filename).stem
    return f"{base}_{random_short_id()}{stored_extension}"


def get_group_dir(group_id: str) -> Path:
    return _data_root() / group_id


def ensure_group_dir_exists(group_id: str) -> Path:
    group_dir = get_group_dir(group_id)
    group_dir.mkdir(parents=True, exist_ok=True)
    return group_dir


def stream_upload_to_disk(upload_file, dest_path: Path, *, max_bytes: int, chunk_size: int = 1024 * 1024) -> int:
    """
    Write UploadFile to disk without loading it fully into memory.

    Note: UploadFile.read() is awaitable; this function is intended to be called from an async context
    where you can `await upload_file.read(...)` while streaming.
    """
    raise NotImplementedError("Use stream_upload_to_disk_async()")


async def stream_upload_to_disk_async(upload_file, dest_path: Path, *, max_bytes: int, chunk_size: int = 1024 * 1024) -> int:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with dest_path.open("wb") as f:
        while True:
            chunk = await upload_file.read(chunk_size)
            if not chunk:
                break
            written += len(chunk)
            if written > max_bytes:
                # Stop early to avoid storing huge uploads.
                raise ValueError("UPLOAD_TOO_LARGE")
            f.write(chunk)
    # Reset file pointer if possible; not required for one-pass handling.
    return written

