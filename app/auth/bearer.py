from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

bearer_scheme = HTTPBearer(auto_error=False)


def require_bearer_user_id(credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> str:
    allowed = set(settings.upload_tokens_list())
    # Dev/testing mode: when no tokens are configured, skip bearer auth.
    if not allowed:
        return "anonymous"

    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")

    token = credentials.credentials

    if token not in allowed:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid bearer token")

    # Simplified: we treat the token itself as the user_id.
    return token

