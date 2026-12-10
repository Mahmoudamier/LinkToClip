"""Link analysis for the web API.

This is the server-side twin of ``apps/desktop/src/app/core/extractor.py``: same
providers, same yt-dlp options, same quality builder — minus Qt, because the API
must never pull in a GUI toolkit.
"""

from __future__ import annotations

from urllib.parse import urljoin

from ltc_api import paths  # noqa: F401  (registers apps/desktop/src on sys.path)

from app.core.format_logic import build_quality_options, human_duration, human_size
from app.core.network import resilient_extract_info
from app.core.ytdlp_options import analysis_options
from app.extraction.registry import detect_provider
from app.models import Platform
from app.paths import ffmpeg_available

# Same messages the desktop app shows, so users get identical explanations.
FRIENDLY_UNSUPPORTED = "هذا الرابط ليس من منصة مدعومة."
FRIENDLY_EMPTY = "لم تُرجع المنصة أي معلومات عن هذا الرابط."


class AnalysisError(Exception):
    """User-facing analysis failure (already translated to Arabic)."""


def platform_name(key: str) -> str:
    return Platform.DISPLAY.get(key, key)


def _friendly_error(exc: Exception, provider=None) -> str:
    message = str(exc).strip() or exc.__class__.__name__
    if provider is not None:
        try:
            message = provider.error_hint(message)
        except Exception:  # noqa: BLE001 - a hint must never mask the real error
            pass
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


def _option_payload(option) -> dict:
    return {
        "key": option.key,
        "label": option.label,
        "detail": option.detail,
        "size": option.size_bytes,
        "size_label": human_size(option.size_bytes),
        "ext": option.ext,
        "best": option.is_best,
        "needs_ffmpeg": option.needs_ffmpeg,
    }


def analyze(raw_url: str) -> dict:
    """Analyse a public link and return a JSON-ready description."""
    provider = detect_provider(raw_url or "")
    if provider is None:
        raise AnalysisError(FRIENDLY_UNSUPPORTED)

    url = provider.normalize(raw_url)
    if not url:
        raise AnalysisError(FRIENDLY_UNSUPPORTED)

    try:
        info = resilient_extract_info(url, analysis_options(provider, flat_playlist=True))
    except Exception as exc:  # noqa: BLE001 - yt-dlp raises many types
        raise AnalysisError(_friendly_error(exc, provider)) from exc

    if not info:
        raise AnalysisError(FRIENDLY_EMPTY)

    entries = [entry for entry in (info.get("entries") or []) if isinstance(entry, dict)]
    is_playlist = info.get("_type") == "playlist" or bool(entries)
    source_info = info
    playlist = None

    if is_playlist:
        if not provider.supports_playlist:
            raise AnalysisError(f"قوائم التشغيل على {provider.display_name} غير مدعومة.")
        if not entries:
            raise AnalysisError("قائمة التشغيل فارغة أو غير متاحة للعموم.")

        base = info.get("webpage_url") or url
        items = []
        for index, entry in enumerate(entries, start=1):
            item_url = entry.get("url") or entry.get("webpage_url") or ""
            if item_url:
                item_url = urljoin(base + "/", item_url)
            duration = entry.get("duration")
            items.append(
                {
                    "index": int(entry.get("playlist_index") or index),
                    "title": str(entry.get("title") or f"عنصر {index}"),
                    "url": item_url,
                    "duration": duration,
                    "duration_label": human_duration(duration),
                    "thumbnail": entry.get("thumbnail"),
                }
            )
        playlist = {
            "title": str(info.get("title") or "قائمة تشغيل"),
            "url": url,
            "thumbnail": info.get("thumbnail"),
            "count": len(items),
            "items": items,
        }

        first_url = items[0]["url"] if items else ""
        if not first_url:
            raise AnalysisError("أول عنصر في قائمة التشغيل ليس له رابط قابل للاستخدام.")
        try:
            source_info = resilient_extract_info(first_url, analysis_options(provider))
        except Exception as exc:  # noqa: BLE001
            raise AnalysisError(_friendly_error(exc, provider)) from exc
        if not source_info:
            raise AnalysisError("تعذّر فحص أول عنصر في قائمة التشغيل.")

    ffmpeg_ok = ffmpeg_available()
    video_options, audio_options = build_quality_options(source_info, ffmpeg_ok)
    if not provider.supports_video:
        video_options = []
    if not provider.supports_audio:
        audio_options = []

    if not video_options and not audio_options:
        raise AnalysisError(
            "لم يتم العثور على صيغ قابلة للتنزيل لهذا الرابط. قد يكون خاصًا أو "
            "محجوبًا جغرافيًا أو غير متاح."
        )

    notes: list[str] = []
    if not ffmpeg_ok:
        notes.append("لم يتم العثور على FFmpeg على الخادم، لذا تم إخفاء الصيغ التي تحتاج دمجًا.")
    if not video_options:
        notes.append(f"يوفر {provider.display_name} الصوت فقط لهذا الرابط.")
    if not audio_options:
        notes.append("لا يتوفر مسار صوت منفصل لهذا الرابط.")

    media_kind = "playlist" if is_playlist else ("video" if video_options else "audio")
    duration = None if is_playlist else source_info.get("duration")

    return {
        "url": url,
        "platform": provider.key,
        "platform_name": platform_name(provider.key),
        "title": (
            playlist["title"] if playlist else str(source_info.get("title") or "بدون عنوان")
        ),
        "thumbnail": source_info.get("thumbnail") or (playlist or {}).get("thumbnail"),
        "duration": duration,
        "duration_label": human_duration(duration),
        "media_kind": media_kind,
        "video": [_option_payload(option) for option in video_options],
        "audio": [_option_payload(option) for option in audio_options],
        "playlist": playlist,
        "notes": notes,
    }


def resolve_download(raw_url: str, mode: str, quality_key: str):
    """Re-analyse and return (provider, info, option) for a download request.

    The server never trusts a selector sent by the client: it looks the quality
    up again in freshly extracted formats.
    """
    provider = detect_provider(raw_url or "")
    if provider is None:
        raise AnalysisError(FRIENDLY_UNSUPPORTED)

    url = provider.normalize(raw_url)
    try:
        info = resilient_extract_info(url, analysis_options(provider, flat_playlist=True))
    except Exception as exc:  # noqa: BLE001
        raise AnalysisError(_friendly_error(exc, provider)) from exc

    entries = [entry for entry in (info.get("entries") or []) if isinstance(entry, dict)]
    is_playlist = info.get("_type") == "playlist" or bool(entries)
    source_info = info
    first_url = ""

    if is_playlist:
        base = info.get("webpage_url") or url
        first = entries[0] if entries else None
        if not first:
            raise AnalysisError("قائمة التشغيل فارغة أو غير متاحة للعموم.")
        first_url = first.get("url") or first.get("webpage_url") or ""
        if first_url:
            first_url = urljoin(base + "/", first_url)
        source_info = resilient_extract_info(first_url, analysis_options(provider))

    ffmpeg_ok = ffmpeg_available()
    video_options, audio_options = build_quality_options(source_info, ffmpeg_ok)
    pool = video_options if mode == "video" else audio_options
    option = next((item for item in pool if str(item.key) == str(quality_key)), None)
    if option is None:
        option = pool[-1] if pool else None
    if option is None:
        raise AnalysisError("هذه الجودة غير متاحة لهذا الرابط الآن. أعد التحليل واختر من جديد.")

    return provider, info, option, is_playlist, first_url
