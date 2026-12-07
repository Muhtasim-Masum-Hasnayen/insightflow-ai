"""FastAPI application entry point. Run with: uvicorn app.main:app --reload (from backend/)."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import APP_NAME, DEBUG
from app.db import init_db

logging.basicConfig(level=logging.DEBUG if DEBUG else logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=APP_NAME,
    version="1.0.0",
    description="Upload CSV/Excel data, clean it, explore dashboards and ask questions in plain language.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
