"""Central configuration. All secrets come from environment variables / .env (never hardcoded)."""
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
IMAGE_API_KEY = os.getenv("IMAGE_API_KEY", "").strip()
IMAGE_MODEL = os.getenv("IMAGE_MODEL", "black-forest-labs/FLUX.1-schnell")
VIDEO_API_KEY = os.getenv("VIDEO_API_KEY", "").strip()
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "25"))

GENERATED_DIR = BASE_DIR / "generated"
SUBDIRS = {k: GENERATED_DIR / k for k in ("summaries", "quizzes", "papers", "infographics", "videos")}
ASSETS_DIR = BASE_DIR / "assets"
for _d in SUBDIRS.values():
    _d.mkdir(parents=True, exist_ok=True)


def key_set(value: str) -> bool:
    """True if an API key looks real (not empty / placeholder)."""
    return bool(value) and not value.startswith("your_")
