"""Platform-specific extraction providers."""

from .base import Provider
from .registry import PROVIDERS, detect_provider, get_provider

__all__ = ["Provider", "PROVIDERS", "detect_provider", "get_provider"]
