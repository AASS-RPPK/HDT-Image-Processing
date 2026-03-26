from __future__ import annotations

import re
from pathlib import Path

from app.core.config import settings


GROUP_ID_RE = re.compile(r"^[a-zA-Z0-9_.-]+$")


def _data_root() -> Path:
    return Path(settings.DATA_PATH).resolve()


def resolve_group_dir(group_id: str) -> Path:
    if not GROUP_ID_RE.match(group_id):
        raise ValueError("Invalid groupId")

    root = _data_root()
    group_dir = (root / group_id).resolve()
    # Prevent path traversal: resolved path must stay under root.
    if str(group_dir) != str(root) and not str(group_dir).startswith(str(root) + "/"):
        raise ValueError("Invalid groupId path")
    return group_dir


def get_dzi_dir(group_id: str) -> Path:
    return resolve_group_dir(group_id) / "dzi"


def find_first_dzi_descriptor(dzi_dir: Path) -> Path | None:
    if not dzi_dir.exists():
        return None
    # Match the reference behavior: choose among entries directly under `dzi/`.
    dzi_files = sorted([p for p in dzi_dir.iterdir() if p.is_file() and p.name.endswith(".dzi")])
    return dzi_files[0] if dzi_files else None


def find_first_files_dir(dzi_dir: Path) -> Path | None:
    if not dzi_dir.exists():
        return None
    # Match the reference behavior: choose among immediate child dirs.
    files_dirs = sorted([p for p in dzi_dir.iterdir() if p.is_dir() and p.name.endswith("_files")])
    return files_dirs[0] if files_dirs else None


def find_thumbnail_file(dzi_dir: Path) -> Path | None:
    if not dzi_dir.exists():
        return None
    thumb_files = sorted(
        [
            p
            for p in dzi_dir.iterdir()
            if p.is_file() and ("thumbnail" in p.name.lower() or "thumb" in p.name.lower())
        ]
    )
    return thumb_files[0] if thumb_files else None


def dzi_descriptor_exists(group_id: str) -> bool:
    return find_first_dzi_descriptor(get_dzi_dir(group_id)) is not None


def tile_mime_type(tile_name: str) -> str:
    ext = Path(tile_name).suffix.lower()
    if ext in {".jpg", ".jpeg"}:
        return "image/jpeg"
    if ext == ".png":
        return "image/png"
    if ext in {".tif", ".tiff"}:
        return "image/tiff"
    return "image/jpeg"


def resolve_tile_file(group_id: str, level: str, tile: str) -> Path:
    dzi_dir = get_dzi_dir(group_id)
    first_files_dir = find_first_files_dir(dzi_dir)
    if not first_files_dir:
        raise FileNotFoundError("No _files directory found")
    return first_files_dir / str(level) / tile


def resolve_thumbnail_file(group_id: str) -> Path:
    dzi_dir = get_dzi_dir(group_id)

    thumb = find_thumbnail_file(dzi_dir)
    if thumb:
        return thumb

    first_files_dir = find_first_files_dir(dzi_dir)
    if not first_files_dir:
        raise FileNotFoundError("No _files directory found")

    fallback = first_files_dir / "0" / "0_0.jpeg"
    if not fallback.exists():
        raise FileNotFoundError("Fallback thumbnail tile missing")
    return fallback

