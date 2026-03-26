from __future__ import annotations

from typing import Any

from pydantic import BaseModel


class ConverterJobPatchRequest(BaseModel):
    state: str
    metadata: dict[str, Any] | None = None

