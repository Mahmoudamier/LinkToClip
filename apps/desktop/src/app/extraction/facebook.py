"""Facebook provider for publicly accessible videos (watch, reels, fb.watch)."""

from __future__ import annotations

from .base import Provider
from ..models import Platform


class FacebookProvider(Provider):
    key = Platform.FACEBOOK
    display_name = "Facebook"
    hosts = ("facebook.com", "fb.watch", "fb.com")
    supports_video = True
    supports_audio = True
    supports_playlist = False

    def error_hint(self, message: str) -> str:
        lowered = message.lower()
        if "log in" in lowered or "login" in lowered or "private" in lowered or "sign in" in lowered:
            return (
                "يتطلب هذا الفيديو على Facebook تسجيل الدخول. تأكد أن المنشور عام "
                "ومشارك برابط مباشر. الفيديوهات الخاصة أو التي تتطلب دخولًا غير مدعومة."
            )
        if "age-restricted" in lowered or "age restricted" in lowered:
            return "هذا الفيديو مقيد بالعمر ويتطلب تسجيل الدخول. الفيديوهات العامة فقط مدعومة."
        if "cannot parse data" in lowered:
            return (
                "لم يعرض Facebook بيانات قابلة للتشغيل لهذا الرابط. افتح المنشور في المتصفح "
                "وانسخ رابط الفيديو المباشر (facebook.com/watch/?v=... أو video.php?v=...). "
                "الفيديوهات الخاصة أو التي تتطلب دخولًا غير مدعومة."
            )
        if "not available" in lowered or "unavailable" in lowered:
            return "يُبلغ Facebook بأن هذا الفيديو غير متاح. ربما تم حذفه أو تقييده."
        return message
