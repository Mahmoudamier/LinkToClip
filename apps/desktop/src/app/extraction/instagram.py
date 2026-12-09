"""Instagram provider for public videos and reels."""

from __future__ import annotations

from .base import Provider
from ..models import Platform


class InstagramProvider(Provider):
    key = Platform.INSTAGRAM
    display_name = "Instagram"
    hosts = ("instagram.com", "instagr.am")
    path_patterns = (r"/reel", r"/reels/", r"/p/", r"/tv/", r"/stories/")
    supports_video = True
    supports_audio = True
    supports_playlist = False

    def error_hint(self, message: str) -> str:
        lowered = message.lower()
        if "login" in lowered or "sign in" in lowered or "private" in lowered:
            return (
                "يتطلب هذا المحتوى على Instagram تسجيل الدخول. يمكن تحميل المنشورات "
                "والريلز العامة ذات الروابط المباشرة فقط."
            )
        if "not available" in lowered:
            return "يُبلغ Instagram بأن هذا المحتوى غير متاح. ربما يكون خاصًا أو محذوفًا."
        return message
