"""Provider interface. Each supported platform implements one provider."""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from urllib.parse import urlsplit

from ..detection import normalize_url


class Provider(ABC):
    key: str = ""
    display_name: str = ""
    hosts: tuple[str, ...] = ()
    # If non-empty, at least one pattern must match the URL path.
    path_patterns: tuple[str, ...] = ()
    supports_video: bool = True
    supports_audio: bool = True
    supports_playlist: bool = False

    def matches(self, url: str) -> bool:
        parsed = urlsplit(normalize_url(url))
        host = (parsed.hostname or "").lower().removeprefix("www.").removeprefix("m.")
        if not any(host == h or host.endswith("." + h) for h in self.hosts):
            return False
        if not self.path_patterns:
            return True
        path = parsed.path.lower()
        return any(re.search(pattern, path) for pattern in self.path_patterns)

    def normalize(self, url: str) -> str:
        return normalize_url(url)

    def extra_options(self) -> dict:
        """Optional yt-dlp options specific to this platform."""
        return {}

    def error_hint(self, message: str) -> str:
        """Turn a platform-specific extraction error into a clear explanation."""
        return message

    def __repr__(self) -> str:  # pragma: no cover - convenience only
        return f"<{self.__class__.__name__}>"
