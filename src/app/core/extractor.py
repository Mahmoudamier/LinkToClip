"""Asynchronous link analysis built on yt-dlp.

Runs off the GUI thread, never starts a download, and never invents metadata.
"""

from __future__ import annotations

import threading
from urllib.parse import urljoin

from PySide6.QtCore import QObject, Signal

from ..extraction.registry import detect_provider
from ..logging_setup import get_logger
from ..constants import MEDIA_AUDIO, MEDIA_PLAYLIST, MEDIA_VIDEO
from ..models import MediaInfo, PlaylistInfo, PlaylistItem
from ..paths import ffmpeg_available
from .format_logic import build_quality_options
from .network import resilient_extract_info
from .ytdlp_options import analysis_options

log = get_logger("analysis")

try:
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError, ExtractorError
except ImportError:  # pragma: no cover - guarded at startup
    YoutubeDL = None  # type: ignore
    DownloadError = Exception  # type: ignore
    ExtractorError = Exception  # type: ignore


def _friendly_error(exc: Exception, provider=None) -> str:
    message = str(exc).strip() or exc.__class__.__name__
    if isinstance(exc, (DownloadError, ExtractorError)) and provider:
        message = provider.error_hint(message)
    lowered = message.lower()
    if "unsupported url" in lowered or "no extractor" in lowered:
        return "هذا الرابط ليس من منصة مدعومة أو أنه غير مكتمل."
    if (
        "http error 0" in lowered
        or "unable to download webpage" in lowered
        or "timed out" in lowered
        or "connection" in lowered
        or "network is unreachable" in lowered
    ):
        return (
            "تعذّر الوصول إلى المنصة بعد عدة محاولات. جرّب مرة أخرى، أو انتظر قليلًا "
            "واستخدم شبكة أخرى إذا استمرت المشكلة."
        )
    if "ffmpeg" in lowered:
        return "مطلوب FFmpeg لقراءة الصيغ المتاحة لهذا الوسيط، لكنه غير موجود."
    return "تعذّر تحليل الرابط. تحقّق منه ثم حاول مرة أخرى."


class AnalysisTask(QObject):
    """Worker object backed by a daemon Python thread (Qt signals marshal results)."""

    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, url: str, provider):
        super().__init__()
        self.url = url
        self.provider = provider
        self._thread = threading.Thread(
            target=self._run, name="LinkToClip-analysis", daemon=True
        )

    def start(self) -> None:
        self._thread.start()

    def _run(self) -> None:
        try:
            info = self._analyze()
            self.succeeded.emit(info)
        except Exception as exc:  # noqa: BLE001 - must never crash the worker thread
            log.exception("Analysis failed for %s", self.url)
            self.failed.emit(_friendly_error(exc, self.provider))

    def _analyze(self) -> MediaInfo:
        if YoutubeDL is None:
            raise RuntimeError("yt-dlp غير مثبت. أعد تثبيت LinkToClip.")

        url = self.provider.normalize(self.url)
        info = resilient_extract_info(url, analysis_options(self.provider, flat_playlist=True))
        if not info:
            raise RuntimeError("لم تُرجع المنصة أي معلومات عن هذا الرابط.")

        entries = [e for e in (info.get("entries") or []) if isinstance(e, dict)]
        is_playlist = info.get("_type") == "playlist" or bool(entries)
        source_info = info
        playlist: PlaylistInfo | None = None

        if is_playlist:
            if not self.provider.supports_playlist:
                raise RuntimeError(f"قوائم التشغيل على {self.provider.display_name} غير مدعومة.")
            if not entries:
                raise RuntimeError("قائمة التشغيل فارغة أو غير متاحة للعموم.")

            items: list[PlaylistItem] = []
            base = info.get("webpage_url") or url
            for index, entry in enumerate(entries, start=1):
                item_url = entry.get("url") or entry.get("webpage_url") or ""
                if item_url:
                    item_url = urljoin(base + "/", item_url)
                items.append(
                    PlaylistItem(
                        index=int(entry.get("playlist_index") or index),
                        id=str(entry.get("id") or ""),
                        title=str(entry.get("title") or f"عنصر {index}"),
                        url=item_url,
                        duration=entry.get("duration"),
                        thumbnail=entry.get("thumbnail"),
                    )
                )
            playlist = PlaylistInfo(
                title=str(info.get("title") or "قائمة تشغيل"),
                url=url,
                thumbnail=info.get("thumbnail"),
                items=items,
                platform=self.provider.key,
            )

            first_url = items[0].url if items else ""
            if not first_url:
                raise RuntimeError("أول عنصر في قائمة التشغيل ليس له رابط قابل للاستخدام.")
            source_info = resilient_extract_info(first_url, analysis_options(self.provider))
            if not source_info:
                raise RuntimeError("تعذّر فحص أول عنصر في قائمة التشغيل.")

        ffmpeg_ok = ffmpeg_available()
        video_options, audio_options = build_quality_options(source_info, ffmpeg_ok)
        if not self.provider.supports_video:
            video_options = []
        if not self.provider.supports_audio:
            audio_options = []

        if not video_options and not audio_options:
            raise RuntimeError(
                "لم يتم العثور على صيغ قابلة للتنزيل لهذا الرابط. قد يكون خاصًا أو "
                "محجوبًا جغرافيًا أو غير متاح."
            )

        notes: list[str] = []
        if not ffmpeg_ok:
            notes.append("لم يتم العثور على FFmpeg، لذا تم إخفاء الصيغ التي تحتاج إلى دمج أو تحويل.")
        if not video_options:
            notes.append(f"يوفر {self.provider.display_name} الصوت فقط لهذا الرابط.")
        if not audio_options:
            notes.append("لا يتوفر مسار صوت منفصل لهذا الرابط.")

        media_kind = MEDIA_PLAYLIST if is_playlist else (MEDIA_VIDEO if video_options else MEDIA_AUDIO)
        return MediaInfo(
            url=url,
            platform=self.provider.key,
            title=playlist.title if playlist else str(source_info.get("title") or "بدون عنوان"),
            thumbnail=source_info.get("thumbnail") or (playlist.thumbnail if playlist else None),
            duration=None if is_playlist else source_info.get("duration"),
            media_kind=media_kind,
            video_options=video_options,
            audio_options=audio_options,
            playlist=playlist,
            notes=notes,
        )


class AnalysisService(QObject):
    """Public API used by the main window."""

    result = Signal(object)
    failed = Signal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._token = 0
        self._tasks: dict[int, AnalysisTask] = {}

    def analyze(self, url: str) -> None:
        provider = detect_provider(url)
        if not provider:
            self.failed.emit("هذا الرابط ليس من منصة مدعومة.")
            return
        self._token += 1
        token = self._token
        task = AnalysisTask(url, provider)

        def on_success(info: MediaInfo) -> None:
            if token == self._token:
                self.result.emit(info)
            self._dispose(token)

        def on_failed(message: str) -> None:
            if token == self._token:
                self.failed.emit(message)
            self._dispose(token)

        task.succeeded.connect(on_success)
        task.failed.connect(on_failed)
        self._tasks[token] = task
        task.start()

    def _dispose(self, token: int) -> None:
        self._tasks.pop(token, None)

    def cancel(self) -> None:
        """Ignore in-flight analysis results (the worker itself is short-lived)."""
        self._token += 1
        self._tasks.clear()
