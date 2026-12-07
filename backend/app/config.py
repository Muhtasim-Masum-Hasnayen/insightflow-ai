"""Central configuration, read from environment variables (see .env.example)."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
CLEAN_DIR = DATA_DIR / "cleaned"
for _d in (UPLOAD_DIR, CLEAN_DIR):
    _d.mkdir(parents=True, exist_ok=True)

APP_NAME = os.getenv("APP_NAME", "InsightFlow AI")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
DATABASE_PATH = os.getenv("DATABASE_PATH", str(DATA_DIR / "insightflow.db"))
MAX_UPLOAD_MB = float(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "none").lower()
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
