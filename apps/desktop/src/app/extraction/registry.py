"""Central registry of platform providers."""

from __future__ import annotations

from .facebook import FacebookProvider
from .instagram import InstagramProvider
from .soundcloud import SoundCloudProvider
from .tiktok import TikTokProvider
from .youtube import YouTubeProvider
from ..models import Platform

PROVIDERS: tuple = (
    YouTubeProvider(),
    FacebookProvider(),
    InstagramProvider(),
    TikTokProvider(),
    SoundCloudProvider(),
)

_BY_KEY = {provider.key: provider for provider in PROVIDERS}


def detect_provider(url: str):
    """Return the first provider that recognises *url*, or None."""
    for provider in PROVIDERS:
        if provider.matches(url):
            return provider
    return None


def get_provider(key: str):
    return _BY_KEY.get(key)


def all_platform_choices() -> list[tuple[str, str]]:
    return [(key, Platform.DISPLAY[key]) for key in (p.key for p in PROVIDERS)]
