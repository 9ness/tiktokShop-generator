"""Central configuration: tiers, models, paths, and constants."""

from pathlib import Path

# ─── Paths ────────────────────────────────────────────────────────────────────

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"
OUTPUTS_DIR = ROOT / "outputs"
TEMP_DIR = ROOT / "temp"
LOGS_DIR = ROOT / "logs"
MUSIC_DIR = DATA_DIR / "music_stock"
DB_PATH = DATA_DIR / "app.db"
DB_URL = f"sqlite:///{DB_PATH}"

# ─── Models ───────────────────────────────────────────────────────────────────

GEMINI_MODEL = "gemini-2.5-flash"
WHISPER_MODEL = "small"

MINIMAX_TTS_ENDPOINT = "https://api.minimax.io/v1/t2a_v2"
MINIMAX_TTS_MODEL = "speech-2.8-turbo"
MINIMAX_VOICE_CLONE_ENDPOINT = "https://api.minimax.io/v1/voice_clone"

# ─── Video output ─────────────────────────────────────────────────────────────

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30
VIDEO_CODEC = "libx264"
AUDIO_CODEC = "aac"
MUSIC_VOLUME = 0.15
VOICE_VOLUME = 1.0
CROSSFADE_DURATION = 0.3  # seconds between clips

# ─── Generation tiers ─────────────────────────────────────────────────────────

TIERS: dict[str, dict] = {
    "test": {
        "name": "Test / Validación",
        "fal_endpoint": "fal-ai/wan-i2v",
        "resolution": "720p",
        "cost_per_second": 0.018,
        "supports_multi_ref": False,
    },
    "budget": {
        "name": "Diario sin ventas",
        "fal_endpoint": "fal-ai/bytedance/seedance/v1.5/pro/image-to-video",
        "resolution": "720p",
        "cost_per_second": 0.026,
        "supports_multi_ref": True,
    },
    "balanced": {
        "name": "Producto con tracción",
        "fal_endpoint": "fal-ai/bytedance/seedance-2.0/fast/image-to-video",
        "resolution": "720p",
        "cost_per_second": 0.10,
        "supports_multi_ref": True,
    },
    "premium": {
        "name": "Hero ad",
        "fal_endpoint": "fal-ai/veo3.1/fast/image-to-video",
        "resolution": "1080p",
        "cost_per_second": 0.10,
        "supports_multi_ref": False,
    },
}

DEFAULT_TIER = "balanced"

# ─── Durations ────────────────────────────────────────────────────────────────

ALLOWED_DURATIONS = [10, 15, 20]  # seconds
DEFAULT_DURATION = 15
CLIP_DURATION = 5  # seconds per individual video clip

# ─── Languages ────────────────────────────────────────────────────────────────

SUPPORTED_LANGUAGES = ["es", "en", "pt"]
DEFAULT_LANGUAGE = "es"

# ─── Hook categories ──────────────────────────────────────────────────────────

HOOK_CATEGORIES = ["curiosidad", "urgencia", "prueba_social", "pov", "lista"]

# ─── Retry policy ─────────────────────────────────────────────────────────────

RETRY_MAX_ATTEMPTS = 3
RETRY_WAIT_MIN = 2   # seconds
RETRY_WAIT_MAX = 10  # seconds

# ─── Drive ────────────────────────────────────────────────────────────────────

DRIVE_SCOPES = ["https://www.googleapis.com/auth/drive.file"]
DRIVE_TOKEN_PATH = ROOT / "token.json"
DRIVE_CREDENTIALS_PATH = ROOT / "credentials.json"
