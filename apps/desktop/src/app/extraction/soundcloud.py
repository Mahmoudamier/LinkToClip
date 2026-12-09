"""SoundCloud provider for public tracks, sets and playlists."""

from __future__ import annotations

from .base import Provider
from ..models import Platform


class SoundCloudProvider(Provider):
    key = Platform.SOUNDCLOUD
    display_name = "SoundCloud"
    hosts = ("soundcloud.com", "on.soundcloud.com", "soundcloud.app.goo.gl", "w.soundcloud.com")
    supports_video = False
    supports_audio = True
    supports_playlist = True

    def error_hint(self, message: str) -> str:
        lowered = message.lower()
        if "private" in lowered or "secret" in lowered:
            return "هذا المقطع على SoundCloud خاص أو محمي برمز سري ولا يمكن تحميله."
        if "geo" in lowered or "not available" in lowered:
            return "يُبلغ SoundCloud بأن هذا المقطع غير متاح في منطقتك."
        if "goo.gl" in lowered:
            return "تعذّر حل رابط SoundCloud المختصر. جرّب الرابط الكامل soundcloud.com/artist/track."
        return message
