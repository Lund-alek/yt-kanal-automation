import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

MODELS_DIR = ROOT / "models"
ASSETS_DIR = ROOT / "assets"
MUSIC_DIR = ASSETS_DIR / "music"
STATE_DIR = ROOT / "state"
OUTPUT_DIR = ROOT / "output"

TOPICS_USED_FILE = STATE_DIR / "topics_used.json"
CURRENT_SCRIPT_FILE = STATE_DIR / "current_script.json"
PUBLISHED_LOG_FILE = STATE_DIR / "published_log.json"

PIPER_VOICE_MODEL = MODELS_DIR / "en_US-lessac-medium.onnx"
SD_MODEL_ID = "stabilityai/sdxl-turbo"

YOUTUBE_CLIENT_SECRET_FILE = ROOT / os.getenv(
    "YOUTUBE_CLIENT_SECRET_FILE", "models/youtube_client_secret.json"
)
YOUTUBE_TOKEN_FILE = ROOT / os.getenv("YOUTUBE_TOKEN_FILE", "models/youtube_token.json")

AUTO_PUBLISH = os.getenv("AUTO_PUBLISH", "true").lower() == "true"

NICHE = "leadership theory and motivation for young leaders"

for d in (MODELS_DIR, ASSETS_DIR, MUSIC_DIR, STATE_DIR, OUTPUT_DIR):
    d.mkdir(parents=True, exist_ok=True)
