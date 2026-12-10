"""Plain data models shared by the business logic and the UI.

These are intentionally framework-independent dataclasses.  No Qt imports here.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields, asdict
from datetime import datetime
from typing import Any

from .constants import STATUS_QUEUED


class Platform:
    YOUTUBE = "youtube"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    TIKTOK = "tiktok"
    SOUNDCLOUD = "soundcloud"

    DISPLAY = {
        YOUTUBE: "YouTube",
        FACEBOOK: "Facebook",
        INSTAGRAM: "Instagram",
        TIKTOK: "TikTok",
        SOUNDCLOUD: "SoundCloud",
    }

    BADGE = {
        YOUTUBE: "YT",
        FACEBOOK: "FB",
        INSTAGRAM: "IG",
        TIKTOK: "TT",
        SOUNDCLOUD: "SC",
    }

    COLORS = {
        YOUTUBE: "#C4302B",
        FACEBOOK: "#1877F2",
        INSTAGRAM: "#C13584",
        TIKTOK: "#111111",
        SOUNDCLOUD: "#FF5500",
    }


@dataclass
class QualityOption:
    """One genuinely available quality choice, built from real yt-dlp formats."""

    key: str
    label: str
    detail: str
    selector: str
    generic_selector: str = ""
    size_bytes: int | None = None
    is_best: bool = False
    needs_merge: bool = False
    needs_ffmpeg: bool = False
    ext: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "QualityOption":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class PlaylistItem:
    index: int
    id: str
    title: str
    url: str
    duration: int | None = None
    thumbnail: str | None = None
    selected: bool = True


@dataclass
class PlaylistInfo:
    title: str
    url: str
    thumbnail: str | None
    items: list[PlaylistItem]
    platform: str

    @property
    def count(self) -> int:
        return len(self.items)

    @property
    def selected_items(self) -> list[PlaylistItem]:
        return [item for item in self.items if item.selected]


@dataclass
class MediaInfo:
    url: str
    platform: str
    title: str
    thumbnail: str | None
    duration: int | None
    media_kind: str
    video_options: list[QualityOption]
    audio_options: list[QualityOption]
    playlist: PlaylistInfo | None = None
    notes: list[str] = field(default_factory=list)


@dataclass
class DownloadRequest:
    """User's selection after analysis, handed to the download manager."""

    info: MediaInfo
    mode: str
    option: QualityOption
    playlist_items: list[PlaylistItem] = field(default_factory=list)

    @property
    def is_playlist(self) -> bool:
        return self.info.playlist is not None


@dataclass
class DownloadRecord:
    """A single entry in the persistent download history."""

    id: str
    title: str
    url: str
    platform: str
    mode: str
    quality_label: str
    format_ext: str = ""
    thumbnail: str = ""
    status: str = STATUS_QUEUED
    progress: float = 0.0
    downloaded_bytes: int = 0
    total_bytes: int = 0
    speed: float = 0.0
    eta: int | None = None
    output_path: str = ""
    error: str = ""
    playlist_name: str = ""
    playlist_index: int = 0
    playlist_total: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    completed_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DownloadRecord":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in data.items() if k in known})
