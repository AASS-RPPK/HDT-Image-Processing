from __future__ import annotations

import zipfile
from pathlib import Path

MEDICAL_EXTS = {".vsi", ".bif", ".mrxs", ".ndpi", ".tif", ".tiff"}
DZI_EXT = ".dzi"


def extract_zip_and_find_medical_or_dzi(zip_path: Path, extract_to_dir: Path) -> tuple[str | None, str | None]:
    """
    Extract ALL entries to `extract_to_dir` and then detect:
      - if any `.dzi` exists -> return (first_dzi_entry, 'dzi')
      - else if any medical image exists -> return (first_medical_entry, 'vsi')
      - else -> (None, None)
    """
    extract_to_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path) as zf:
        members = zf.infolist()

        first_dzi: str | None = None
        first_medical: str | None = None

        for m in members:
            name = m.filename
            lower = name.lower()
            if first_dzi is None and lower.endswith(DZI_EXT):
                first_dzi = name
            if first_medical is None:
                p = Path(name)
                if p.suffix.lower() in MEDICAL_EXTS:
                    first_medical = name

        # Extract all entries with path traversal protection.
        root_resolved = extract_to_dir.resolve()
        for m in members:
            # Ignore directory entries: zipfile will create them as needed.
            target = (extract_to_dir / m.filename).resolve()
            if str(target) != str(root_resolved) and not str(target).startswith(str(root_resolved) + "/"):
                raise ValueError(f"Unsafe zip entry path: {m.filename}")
            zf.extract(m, extract_to_dir)

    if first_dzi:
        return first_dzi, "dzi"
    if first_medical:
        return first_medical, "vsi"
    return None, None

