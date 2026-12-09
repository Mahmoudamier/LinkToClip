"""Path resolution that works both from source and from a PyInstaller one-folder build.

Nothing in this module should depend on a particular user name, desktop path or
installation directory.  User data always lives under %APPDATA% so the folder can
be copied or moved anywhere.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from .constants import APP_NAME

FALLBACK_DATA_DIRNAME = ".appdata"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False)) and hasattr(sys, "_MEIPASS")


def source_root() -> Path:
    """Repository/project root (works in source and frozen layouts)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def app_dir() -> Path:
    """Directory that contains the executable (or the project root in dev)."""
    return source_root()


def resource_dir() -> Path:
    """Bundled read-only resources."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass) / "assets"
    return app_dir() / "assets"


def assets_dir() -> Path:
    return resource_dir()


def user_data_dir() -> Path:
    """Writable per-user application data directory."""
    base = os.environ.get("APPDATA")
    path = Path(base) / APP_NAME if base else Path.home() / ".config" / APP_NAME
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return path
    except OSError:
        # Last resort: keep data next to the app (still relative, never absolute
        # to a developer machine).  Useful for locked-down portable setups.
        portable = app_dir() / FALLBACK_DATA_DIRNAME
        portable.mkdir(parents=True, exist_ok=True)
        return portable


def bundled_tools_dir() -> Path | None:
    """Directory containing bundled ffmpeg.exe / ffprobe.exe, if present."""
    candidate = app_dir() / "tools"
    if candidate.is_dir() and (candidate / "ffmpeg.exe").is_file():
        return candidate
    return None


def ffmpeg_path() -> str | None:
    bundled = bundled_tools_dir()
    if bundled and (bundled / "ffmpeg.exe").is_file():
        return str(bundled / "ffmpeg.exe")
    found = shutil.which("ffmpeg")
    return found if found else None


def ffprobe_path() -> str | None:
    bundled = bundled_tools_dir()
    if bundled and (bundled / "ffprobe.exe").is_file():
        return str(bundled / "ffprobe.exe")
    found = shutil.which("ffprobe")
    return found if found else None


def ffmpeg_available() -> bool:
    return ffmpeg_path() is not None


def cookies_file() -> Path | None:
    """Optional user-owned Netscape cookies file for authorised/private content."""
    candidate = user_data_dir() / "cookies.txt"
    return candidate if candidate.is_file() else None


def default_download_dir() -> Path:
    base = os.environ.get("USERPROFILE") or str(Path.home())
    return Path(base) / "Downloads" / "LinkToClip"
