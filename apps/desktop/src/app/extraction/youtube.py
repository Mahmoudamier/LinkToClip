"""YouTube provider: individual videos, Shorts, live URLs and playlists."""

from __future__ import annotations

from .base import Provider
from ..models import Platform


class YouTubeProvider(Provider):
    key = Platform.YOUTUBE
    display_name = "YouTube"
    hosts = ("youtube.com", "youtube-nocookie.com", "youtu.be")
    supports_video = True
    supports_audio = True
    supports_playlist = True

    def error_hint(self, message: str) -> str:
        lowered = message.lower()
        if "sign in" in lowered or "private" in lowered:
            return "هذا الفيديو خاص أو يتطلب تسجيل الدخول إلى YouTube. حمّل LinkToClip الوسائط المتاحة للعموم فقط."
        if "age" in lowered and "confirm" in lowered:
            return "يتطلب هذا الفيديو تأكيد العمر على YouTube، لذا لا يمكن تحميله بشكل مجهول."
        if "member" in lowered or "premium" in lowered:
            return "يبدو أن هذا المحتوى مخصص للأعضاء أو Premium وليس متاحًا للعموم."
        if "unavailable" in lowered:
            return "يُبلغ YouTube بأن هذا الفيديو غير متاح (محذوف أو محجوب أو مقيد جغرافيًا)."
        if "bot" in lowered or "rate limit" in lowered or "http error 429" in lowered:
            return "يقيّد YouTube الطلبات من هذه الشبكة حاليًا. انتظر دقائق قليلة ثم حاول مرة أخرى."
        return message
