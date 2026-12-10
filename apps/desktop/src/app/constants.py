"""Application-wide constants. Keep this file free of UI and heavy imports."""

import sys

APP_NAME = "LinkToClip_Windows"

# Human-facing platform label used by the window title, the about box and the
# settings screen.  The same code base ships as the Windows, macOS and Linux
# build, so these strings must not hardcode "Windows".
if sys.platform == "win32":
    APP_PLATFORM = "Windows"
    APP_PLATFORM_DETAIL = "Windows 10/11 (64-bit)"
    APP_TOOL_NAME = "ffmpeg.exe"
elif sys.platform == "darwin":
    APP_PLATFORM = "macOS"
    APP_PLATFORM_DETAIL = "macOS 12+ (Intel / Apple Silicon)"
    APP_TOOL_NAME = "ffmpeg"
else:
    APP_PLATFORM = "Linux"
    APP_PLATFORM_DETAIL = "Linux (x86_64)"
    APP_TOOL_NAME = "ffmpeg"
APP_DISPLAY_NAME = "LinkToClip"
APP_TAGLINE = "الصق الرابط ← اختر الجودة ← ابدأ التحميل."
APP_VERSION = "1.0.4"
APP_ORG = "LinkToClip"
APP_AUTHOR = "LinkToClip contributors"
APP_REPO = "Mahmoudamier/LinkToClip_Windows"
APP_GITHUB = f"https://github.com/{APP_REPO}"
APP_RELEASES_URL = f"{APP_GITHUB}/releases/latest"
APP_RELEASES_API = f"https://api.github.com/repos/{APP_REPO}/releases/latest"
APP_DOWNLOAD_URL = f"{APP_GITHUB}/releases/latest/download/LinkToClip_Windows_Portable.zip"
APP_ANDROID_URL = "https://github.com/Mahmoudamier/LinkToClip"

# Media kind values used throughout the app.
MEDIA_VIDEO = "video"
MEDIA_AUDIO = "audio"
MEDIA_PLAYLIST = "playlist"

# Download status values.
STATUS_QUEUED = "queued"
STATUS_DOWNLOADING = "downloading"
STATUS_PAUSED = "paused"
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"
STATUS_CANCELLED = "cancelled"

THEMES = ("system", "light", "dark")
MODES = ("video", "audio")

# Only these keys are persisted; a new version can add more with safe defaults.
SETTINGS_FILENAME = "settings.json"
HISTORY_FILENAME = "downloads.json"
LOG_FILENAME = "app.log"
COOKIES_FILENAME = "cookies.txt"  # optional, user-supplied, for their own account

DEFAULT_MAX_CONCURRENT = 2
DEFAULT_MODE = "video"
DEFAULT_QUALITY = "best"
DEFAULT_THEME = "light"
