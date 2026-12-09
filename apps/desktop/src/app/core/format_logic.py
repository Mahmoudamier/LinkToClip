"""Build the *real* quality choices shown in the UI from yt-dlp format data.

No quality is invented: every option maps back to an actual format returned by
the platform.  Options are sorted lowest -> highest and the best one is marked.
Some Facebook videos expose only an ``sd``/``hd`` source format without codec or
resolution metadata; those are shown honestly as "Source" instead of being
silently discarded.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from ..models import QualityOption


_KNOWN_EXTS = {"mp4", "m4a", "mp3", "webm", "opus", "ogg", "mov", "flv"}

# Editing programs (Premiere, After Effects, DaVinci, CapCut, ...) are most
# reliable with H.264 video and AAC audio inside an MP4 container.  Platforms
# often expose VP9/AV1 + Opus as the "best" streams, and merging those into MP4
# produces a file that plays in browsers but opens without audio (or not at
# all) in editors.  The ranks below make the app choose compatible streams
# whenever the platform actually offers them.
_VIDEO_CODEC_PREFERENCE = {
    "avc1": 6,
    "h264": 6,
    "avc3": 6,
    "hvc1": 4,
    "hev1": 4,
    "hevc": 4,
    "h265": 4,
    "vp9": 2,
    "vp09": 2,
    "av01": 1,
    "av1": 1,
}
_AUDIO_CODEC_PREFERENCE = {
    "mp4a": 6,
    "aac": 6,
    "mp3": 5,
    "opus": 2,
    "vorbis": 1,
}
# Selector fragment that prefers an AAC/M4A audio stream but still falls back
# to whatever audio the platform exposes.
_COMPAT_AUDIO = "bestaudio[acodec^=mp4a]/bestaudio[ext=m4a]/bestaudio"
_COMPAT_AUDIO_GENERIC = "ba[acodec^=mp4a]/ba[ext=m4a]/ba"


def human_size(num_bytes: int | float | None) -> str:
    if not num_bytes or num_bytes <= 0:
        return ""
    units = ("B", "KB", "MB", "GB")
    value = float(num_bytes)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)} B"
            return f"{value:.1f} {unit}"
        value /= 1024
    return ""


def human_duration(seconds: int | None) -> str:
    if not seconds or seconds < 0:
        return ""
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def _label_for_height(height: int) -> str:
    if height >= 2160:
        return f"{height}p 4K"
    if height >= 1440:
        return f"{height}p 2K"
    if height >= 1080:
        return f"{height}p Full HD"
    if height >= 720:
        return f"{height}p HD"
    return f"{height}p"


def _number(value, default=0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _format_size(fmt: dict) -> int | None:
    for key in ("filesize", "filesize_approx"):
        value = fmt.get(key)
        if isinstance(value, (int, float)) and value > 0:
            return int(value)
    return None


def _format_url(fmt: dict) -> str:
    return str(fmt.get("url") or "")


def _format_ext(fmt: dict) -> str:
    ext = str(fmt.get("ext") or "").lower()
    if ext in _KNOWN_EXTS:
        return ext
    path = urlsplit(_format_url(fmt)).path
    suffix = path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
    return suffix if suffix in _KNOWN_EXTS else "mp4"


def _codec(fmt: dict, key: str) -> str:
    return str(fmt.get(key) or "none").lower()


def _codec_score(fmt: dict, key: str, preferences: dict[str, int]) -> int:
    codec = _codec(fmt, key)
    for prefix, score in preferences.items():
        if codec.startswith(prefix):
            return score
    return 0


def _has_media_stream(fmt: dict) -> bool:
    return _codec(fmt, "vcodec") != "none" or _codec(fmt, "acodec") != "none"


def _best_in_group(candidates: list[dict]) -> dict:
    """Prefer editor-friendly codecs, then mp4/m4a, then bitrate/size."""

    def rank(fmt: dict):
        video_score = _codec_score(fmt, "vcodec", _VIDEO_CODEC_PREFERENCE)
        audio_score = _codec_score(fmt, "acodec", _AUDIO_CODEC_PREFERENCE)
        has_video = _codec(fmt, "vcodec") != "none"
        ext = _format_ext(fmt)
        ext_bonus = {
            "mp4": 3,
            "m4a": 3,
            "mp3": 3,
            "mov": 3,
            "webm": 1,
            "opus": 1,
            "ogg": 1,
        }.get(ext, 1)
        format_id = str(fmt.get("format_id") or "").lower()
        id_bonus = 2 if "hd" in format_id else 1 if "sd" in format_id else 0
        bitrate = _number(fmt.get("tbr"))
        size = _format_size(fmt) or 0
        if has_video:
            # Video quality (bitrate) matters before "has audio already"; when
            # separate streams are merged we still choose an AAC track.
            return (video_score, ext_bonus, bitrate, size, audio_score, id_bonus)
        return (video_score, audio_score, ext_bonus, bitrate, size, id_bonus)

    return max(candidates, key=rank)


def _has_aac_audio(formats: list[dict]) -> bool:
    return any(
        _codec_score(fmt, "acodec", {"mp4a": 1, "aac": 1}) > 0
        for fmt in formats
        if _codec(fmt, "acodec") != "none"
    )


def _compat_audio_selector(audio_formats: list[dict]) -> str:
    """Use a known-AAC stream when one exists, otherwise the generic bestaudio."""
    return _COMPAT_AUDIO if _has_aac_audio(audio_formats) else "bestaudio"


def _video_codec_label(fmt: dict) -> str:
    codec = _codec(fmt, "vcodec")
    if codec.startswith(("avc1", "avc3", "h264")):
        return "H.264"
    if codec.startswith(("hvc1", "hev1", "hevc", "h265")):
        return "HEVC"
    if codec.startswith(("vp9", "vp09")):
        return "VP9"
    if codec.startswith(("av01", "av1")):
        return "AV1"
    return ""


def _source_detail(fmt: dict, prefix: str = "") -> str:
    parts = [_format_ext(fmt).upper()]
    format_id = str(fmt.get("format_id") or "").lower()
    if "hd" in format_id:
        parts.append("مصدر HD")
    elif "sd" in format_id:
        parts.append("مصدر SD")
    else:
        parts.append("المصدر")
    detail = " · ".join(parts)
    return f"{prefix} · {detail}" if prefix else detail


def build_quality_options(
    info: dict,
    ffmpeg_available: bool = True,
    known_durations: dict[int, int] | None = None,
) -> tuple[list[QualityOption], list[QualityOption]]:
    """Return (video_options, audio_options) for one analysed media item."""
    formats = [f for f in (info.get("formats") or []) if isinstance(f, dict)]

    # Some extractors return a single playable URL at the top level instead of
    # a formats list.  Treat it as a real source format, not as missing media.
    if not formats and info.get("url"):
        formats = [
            {
                "format_id": "source",
                "url": info["url"],
                "ext": info.get("ext") or "",
                "vcodec": info.get("vcodec") or "none",
                "acodec": info.get("acodec") or "none",
                "width": info.get("width"),
                "height": info.get("height"),
                "tbr": info.get("tbr"),
                "abr": info.get("abr"),
                "filesize": info.get("filesize"),
                "filesize_approx": info.get("filesize_approx"),
            }
        ]

    duration = int(_number(info.get("duration")))
    known_durations = known_durations or {}

    # Ignore storyboard/thumbnail-only formats and entries with no playable URL.
    formats = [f for f in formats if _has_media_stream(f) or _format_url(f)]

    video_candidates: dict[int, list[dict]] = {}
    source_videos: list[dict] = []
    audio_only: list[dict] = []
    audio_all: list[dict] = []

    for fmt in formats:
        vcodec = _codec(fmt, "vcodec")
        acodec = _codec(fmt, "acodec")
        if vcodec != "none":
            height = int(_number(fmt.get("height")))
            if height > 0:
                video_candidates.setdefault(height, []).append(fmt)
            elif _format_url(fmt):
                source_videos.append(fmt)
        elif acodec != "none":
            audio_all.append(fmt)
            audio_only.append(fmt)
        elif _format_url(fmt):
            # Facebook's legacy sd/hd formats: playable, but no codec metadata.
            source_videos.append(fmt)

    best_audio = _best_in_group(audio_only or audio_all) if (audio_only or audio_all) else None
    audio_bitrate_estimate = 0
    if best_audio is not None:
        audio_bitrate_estimate = int(_number(best_audio.get("tbr")) or _number(best_audio.get("abr")))
    merged_audio = _compat_audio_selector(audio_only or audio_all)

    video_options: list[QualityOption] = []
    for height in sorted(video_candidates):
        chosen = _best_in_group(video_candidates[height])
        is_progressive = _codec(chosen, "acodec") != "none"
        needs_merge = not is_progressive
        if needs_merge and not ffmpeg_available:
            continue

        fmt_id = str(chosen.get("format_id") or "")
        if needs_merge:
            selector = f"{fmt_id}+{merged_audio}"
            # Playlist items are resolved independently, so use a generic
            # selector that still prefers H.264 video and AAC audio.
            generic = (
                f"bv*[height={height}][vcodec^=avc1]+{_COMPAT_AUDIO_GENERIC}/"
                f"bv*[height={height}][vcodec^=avc1]+ba/"
                f"bv*[height={height}]+{_COMPAT_AUDIO_GENERIC}/"
                f"bv*[height={height}]+ba/"
                f"b[height={height}]/best[height={height}]/fail"
            )
        else:
            selector = fmt_id
            generic = f"b[height={height}]/best[height={height}]/fail"

        size = _format_size(chosen)
        if needs_merge and size and duration and audio_bitrate_estimate:
            size += int(audio_bitrate_estimate * 1000 * duration / 8)

        fps = int(_number(chosen.get("fps")))
        detail_parts = [_format_ext(chosen).upper()]
        codec_label = _video_codec_label(chosen)
        if codec_label:
            detail_parts.append(codec_label)
        if needs_merge:
            detail_parts.append("مدموج")
        if fps:
            detail_parts.append(f"{fps} fps")
        video_options.append(
            QualityOption(
                key=str(height),
                label=_label_for_height(height),
                detail=" · ".join(detail_parts),
                selector=selector,
                generic_selector=generic,
                size_bytes=size,
                needs_merge=needs_merge,
                needs_ffmpeg=needs_merge,
                ext=_format_ext(chosen),
            )
        )

    # Only add the source option when no resolution-labelled video exists;
    # otherwise it would duplicate known qualities with an unclear label.
    source_video = _best_in_group(source_videos) if source_videos and not video_options else None
    if source_video is not None:
        source_id = str(source_video.get("format_id") or "source")
        video_options.append(
            QualityOption(
                key="source",
                label="المصدر",
                detail=_source_detail(source_video),
                selector=source_id,
                generic_selector=f"{source_id}/best/fail",
                size_bytes=_format_size(source_video),
                ext=_format_ext(source_video),
            )
        )

    audio_options: list[QualityOption] = []
    by_bitrate: dict[int, list[dict]] = {}
    for fmt in (audio_only or audio_all):
        bitrate = int(round(_number(fmt.get("abr")) or _number(fmt.get("tbr"))))
        if bitrate > 0:
            by_bitrate.setdefault(bitrate, []).append(fmt)

    for bitrate in sorted(by_bitrate):
        chosen = _best_in_group(by_bitrate[bitrate])
        source_ext = _format_ext(chosen)
        is_audio_only = _codec(chosen, "vcodec") == "none"
        # Keep the source audio stream untouched whenever it is already audio-only.
        target_ext = source_ext if is_audio_only else "m4a"
        needs_ffmpeg = not is_audio_only
        if needs_ffmpeg and not ffmpeg_available:
            continue

        fmt_id = str(chosen.get("format_id") or "")
        size = _format_size(chosen)
        if not size and duration:
            size = int(bitrate * 1000 * duration / 8)

        audio_options.append(
            QualityOption(
                key=str(bitrate),
                label=f"{bitrate} kbps",
                detail=f"{target_ext.upper()}" + (" · مُحوَّل" if needs_ffmpeg else ""),
                selector=fmt_id,
                generic_selector=f"ba[abr={bitrate}]/bestaudio/fail",
                size_bytes=size,
                needs_ffmpeg=needs_ffmpeg,
                ext=target_ext,
            )
        )

    # A playable source video can also provide audio when no audio-only stream
    # is exposed.  Label it clearly and only offer it when FFmpeg is available.
    if not audio_options and source_video is not None and ffmpeg_available:
        source_id = str(source_video.get("format_id") or "source")
        audio_options.append(
            QualityOption(
                key="source",
                label="صوت المصدر",
                detail=_source_detail(source_video, "مستخرج من الفيديو"),
                selector=source_id,
                generic_selector=f"{source_id}/best/fail",
                size_bytes=None,
                needs_ffmpeg=True,
                ext="m4a",
            )
        )

    if video_options:
        video_options[-1].is_best = True
    if audio_options:
        audio_options[-1].is_best = True
    _ = known_durations
    return video_options, audio_options
