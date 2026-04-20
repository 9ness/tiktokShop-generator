"""File and path helpers used across the pipeline."""

import base64
import shutil
import uuid
from pathlib import Path

import httpx

from src.config import TEMP_DIR


def make_temp_path(suffix: str) -> Path:
    """Return a unique path inside temp/ with the given extension (e.g. '.mp4')."""
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    return TEMP_DIR / f"{uuid.uuid4().hex}{suffix}"


def clean_temp(keep: list[Path] | None = None) -> None:
    """Delete all files in temp/ except those in *keep*."""
    keep_set = {str(p) for p in (keep or [])}
    for f in TEMP_DIR.iterdir():
        if f.is_file() and str(f) not in keep_set:
            f.unlink(missing_ok=True)


def image_to_data_uri(path: Path) -> str:
    """Encode an image file as a base64 data URI (for fal.ai image_url)."""
    suffix = path.suffix.lower().lstrip(".")
    mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
            "webp": "image/webp"}.get(suffix, "image/jpeg")
    data = base64.b64encode(path.read_bytes()).decode()
    return f"data:{mime};base64,{data}"


def download_to_temp(url: str, suffix: str = ".mp4") -> Path:
    """Download a URL to a temp file and return its path."""
    dest = make_temp_path(suffix)
    with httpx.stream("GET", url, follow_redirects=True, timeout=120) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_bytes(chunk_size=8192):
                f.write(chunk)
    return dest


def copy_to_outputs(src: Path, dest: Path) -> Path:
    """Copy a file to outputs/, creating the dir if needed."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return dest
