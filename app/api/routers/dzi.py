from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.services.dzi_storage import (
    find_first_dzi_descriptor,
    get_dzi_dir,
    resolve_thumbnail_file,
    resolve_tile_file,
    tile_mime_type,
)

router = APIRouter()


@router.get("/dzi/{groupId}/dzi.dzi")
def get_dzi_descriptor(groupId: str) -> FileResponse:
    try:
        dzi_dir = get_dzi_dir(groupId)
        if not dzi_dir.exists():
            raise FileNotFoundError("dzi_dir missing")
        dzi_file = find_first_dzi_descriptor(dzi_dir)
        if not dzi_file:
            raise FileNotFoundError("No .dzi descriptor found")
        return FileResponse(dzi_file, media_type="application/xml")
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    except FileNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")


@router.get("/dzi/{groupId}/dzi_files/{level}/{tile}")
def get_dzi_tile(groupId: str, level: str, tile: str) -> FileResponse:
    try:
        tile_path = resolve_tile_file(groupId, level, tile)
        if not tile_path.exists():
            raise FileNotFoundError("tile missing")
        return FileResponse(tile_path, media_type=tile_mime_type(tile))
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    except FileNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")


@router.get("/dzi/{groupId}/{filesDir}/{level}/{tile}")
def get_dzi_tile_dynamic(groupId: str, filesDir: str, level: str, tile: str) -> FileResponse:
    """Serve Deep Zoom tiles for descriptor-specific *_files folder names.

    Some converters emit descriptors that reference `<name>_files/` instead of
    `dzi_files/`. OpenSeadragon follows that URL from the descriptor, so we
    expose a dynamic route as a compatibility fallback.
    """
    try:
        if not filesDir.endswith("_files"):
            raise ValueError("Invalid tiles directory")
        if "/" in filesDir or "\\" in filesDir:
            raise ValueError("Invalid tiles directory")

        tile_path = get_dzi_dir(groupId) / filesDir / str(level) / tile
        if not tile_path.exists():
            raise FileNotFoundError("tile missing")
        return FileResponse(tile_path, media_type=tile_mime_type(tile))
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    except FileNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")


@router.get("/dzi/{groupId}/thumbnail.jpg")
def get_thumbnail(groupId: str) -> FileResponse:
    try:
        dzi_dir = get_dzi_dir(groupId)
        if not dzi_dir.exists():
            raise FileNotFoundError("dzi_dir missing")

        thumb_path = resolve_thumbnail_file(groupId)
        return FileResponse(thumb_path, media_type="image/jpeg")
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    except FileNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

