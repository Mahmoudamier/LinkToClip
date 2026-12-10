"""Path resolution that works in source, in a PyInstaller bundle, and on every
desktop platform.

Nothing here depends on a particular user name, desktop path or installation
directory.

User data locations (unchanged for Windows):

* Windows ............ ``%APPDATA%\\LinkToClip_Windows``
* macOS .............. ``~/Library/Application Support/LinkToClip``
* Linux .............. ``$XDG_DATA_HOME/LinkToClip`` or ``~/.local/share/LinkToClip``

FFmpeg/FFprobe are looked up in ``tools/`` next to the executable first (the
portable builds bundle them there) and then on ``PATH``.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from .constants import APP_NAME

FALLBACK_DATA_DIRNAME = ".appdata"

IS_WINDOWS = sys.platform == "win32"
IS_MACOS = sys.platform == "darwin"

# The binary names and folder names differ per platform.  On Windows everything
# stays exactly as it has always been (APP_NAME + .exe) so existing installs keep
# reading the same settings/history files.
_FFMPEG_NAME = "ffmpeg.exe" if IS_WINDOWS else "ffmpeg"
_FFPROBE_NAME = "ffprobe.exe" if IS_WINDOWS else "ffprobe"

_MACOS_TOOL_DIRS = ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin")
_LINUX_TOOL_DIRS = ("/usr/local/bin", "/usr/bin", "/snap/bin", "/var/lib/flatpak/exports/bin")


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False)) and hasattr(sys, "_MEIPASS")


def source_root() -> Path:
    """Repository/project root (works in source and frozen layouts)."""
    if is_frozen():
        if IS_MACOS:
            # Contents/MacOS/<binary> -> the .app bundle root
            executable = Path(sys.executable).resolve()
            for parent in executable.parents:
                if parent.suffix == ".app":
                    return parent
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


def _data_dir_name() -> str:
    # Windows keeps the historical folder name so upgrades do not lose data.
    return APP_NAME if IS_WINDOWS else "LinkToClip"


def user_data_dir() -> Path:
    """Writable per-user application data directory."""
    if IS_WINDOWS:
        base = os.environ.get("APPDATA")
        path = Path(base) / _data_dir_name() if base else Path.home() / ".config" / _data_dir_name()
    elif IS_MACOS:
        path = Path.home() / "Library" / "Application Support" / _data_dir_name()
    else:
        base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        path = Path(base) / _data_dir_name()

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
    """Directory containing bundled FFmpeg/FFprobe binaries, if present."""
    candidates = [app_dir() / "tools"]
    if IS_MACOS and is_frozen():
        # PyInstaller puts the executable in Contents/MacOS; tools travel beside it.
        candidates.append(Path(sys.executable).resolve().parent / "tools")
    for candidate in candidates:
        if candidate.is_dir() and (candidate / _FFMPEG_NAME).is_file():
            return candidate
    return None


def _find_tool(name: str, extra_dirs: tuple[str, ...] = ()) -> str | None:
    bundled = bundled_tools_dir()
    if bundled and (bundled / name).is_file():
        return str(bundled / name)
    found = shutil.which(name)
    if found:
        return found
    for directory in extra_dirs:
        candidate = Path(directory) / name
        if candidate.is_file():
            return str(candidate)
    return None


def ffmpeg_path() -> str | None:
    dirs = _MACOS_TOOL_DIRS if IS_MACOS else (() if IS_WINDOWS else _LINUX_TOOL_DIRS)
    if IS_WINDOWS:
        bundled = bundled_tools_dir()
        if bundled and (bundled / "ffmpeg.exe").is_file():
            return str(bundled / "ffmpeg.exe")
        found = shutil.which("ffmpeg")
        return found if found else None
    return _find_tool(_FFMPEG_NAME, dirs)


def ffprobe_path() -> str | None:
    dirs = _MACOS_TOOL_DIRS if IS_MACOS else (() if IS_WINDOWS else _LINUX_TOOL_DIRS)
    if IS_WINDOWS:
        bundled = bundled_tools_dir()
        if bundled and (bundled / "ffprobe.exe").is_file():
            return str(bundled / "ffprobe.exe")
        found = shutil.which("ffprobe")
        return found if found else None
    return _find_tool(_FFPROBE_NAME, dirs)


def ffmpeg_available() -> bool:
    return ffmpeg_path() is not None


def cookies_file() -> Path | None:
    """Optional user-owned Netscape cookies file for authorised/private content."""
    candidate = user_data_dir() / "cookies.txt"
    return candidate if candidate.is_file() else None


def default_download_dir() -> Path:
    if IS_WINDOWS:
        base = os.environ.get("USERPROFILE") or str(Path.home())
    else:
        base = str(Path.home())
    return Path(base) / "Downloads" / "LinkToClip"
