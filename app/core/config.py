from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    PORT: int = Field(default=8000, ge=1, le=65535)
    DATABASE_URL: str
    DATA_PATH: str = Field(default="./data/input")

    CONVERTER_USERNAME: str
    CONVERTER_PASSWORD: str

    # Simplified upload auth: allow users whose Bearer token matches one of the configured tokens.
    UPLOAD_TOKENS: str = ""

    # Comma-separated allowed origins for CORS.
    CORS_ORIGINS: str = ""

    MAX_UPLOAD_SIZE_BYTES: int = Field(default=5 * 1024 * 1024 * 1024, ge=1)

    @field_validator("UPLOAD_TOKENS", mode="before")
    @classmethod
    def _normalize_upload_tokens(cls, v: object) -> str:
        if v is None:
            return ""
        return str(v)

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def _normalize_cors_origins(cls, v: object) -> str:
        if v is None:
            return ""
        return str(v)

    def upload_tokens_list(self) -> list[str]:
        raw = self.UPLOAD_TOKENS.strip()
        if not raw:
            return []
        return [t.strip() for t in raw.split(",") if t.strip()]

    def cors_origins_list(self) -> list[str]:
        raw = self.CORS_ORIGINS.strip()
        if not raw:
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]


settings = Settings()

