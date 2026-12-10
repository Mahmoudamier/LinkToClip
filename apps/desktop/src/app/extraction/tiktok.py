"""TikTok provider for public videos (full, vm./vt. short links and /t/ links)."""

from __future__ import annotations

from .base import Provider
from ..models import Platform


class TikTokProvider(Provider):
    key = Platform.TIKTOK
    display_name = "TikTok"
    hosts = ("tiktok.com",)
    supports_video = True
    supports_audio = True
    supports_playlist = False

    def error_hint(self, message: str) -> str:
        lowered = message.lower()
        if "private" in lowered or "login" in lowered or "sign in" in lowered:
            return "هذا الفيديو على TikTok خاص أو يتطلب تسجيل الدخول. الفيديوهات العامة فقط مدعومة."
        if "ip address is blocked" in lowered or "blocked from accessing" in lowered:
            return "حظر TikTok الطلبات من هذه الشبكة لهذا الفيديو. حاول لاحقًا أو من شبكة أخرى."
        if "unexpected response" in lowered or "fresh cookies" in lowered:
            return "لم يُرجع TikTok بيانات قابلة للتشغيل لهذا الفيديو. ربما يكون خاصًا أو محذوفًا أو محجوبًا مؤقتًا."
        if "unsupported url" in lowered and "www.tiktok.com/?_r=1" in lowered:
            return "انتهت صلاحية رابط TikTok المختصر أو أنه لا يشير إلى فيديو. انسخ الرابط الكامل من تطبيق TikTok."
        if "removed" in lowered or "unavailable" in lowered:
            return "يُبلغ TikTok بأن هذا الفيديو غير متاح أو تم حذفه."
        return message
