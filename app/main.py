from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routers.converter import router as converter_router
from app.api.routers.dzi import router as dzi_router
from app.api.routers.status import router as status_router
from app.api.routers.upload import router as upload_router
from app.core.config import settings
from app.db.init_db import init_db

app = FastAPI(title="HDT Image Processing (FastAPI)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router)
app.include_router(converter_router)
app.include_router(status_router)
app.include_router(dzi_router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()

