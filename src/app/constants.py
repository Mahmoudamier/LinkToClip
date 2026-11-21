"""Application-wide constants. Keep this file free of UI and heavy imports."""

APP_NAME = "LinkToClip_Windows"
APP_DISPLAY_NAME = "LinkToClip"
APP_TAGLINE = "الصق الرابط ← اختر الجودة ← ابدأ التحميل."
APP_VERSION = "1.0.2"
APP_ORG = "LinkToClip"
APP_AUTHOR = "LinkToClip contributors"
APP_GITHUB = "https://github.com/LinkToClip/LinkToClip_Windows"  # update with your repository URL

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
