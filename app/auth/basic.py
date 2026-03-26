from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.core.config import settings

basic_scheme = HTTPBasic(auto_error=True)


def require_converter_basic_auth(credentials: HTTPBasicCredentials = Depends(basic_scheme)) -> None:
    correct_user = credentials.username == settings.CONVERTER_USERNAME
    correct_pass = credentials.password == settings.CONVERTER_PASSWORD
    if not (correct_user and correct_pass):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid converter basic auth",
            headers={"WWW-Authenticate": "Basic"},
        )

