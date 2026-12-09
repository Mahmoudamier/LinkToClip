"""Guarantee that downloaded videos open in editing software.

Even with a careful format selection, some platforms only expose VP9/AV1 video
or Opus audio.  Merging those into an MP4 container can produce a file that
plays in a browser/media player but opens without sound (or fails to import) in
Premiere, After Effects, DaVinci Resolve, CapCut and similar editors.

This module probes the finished file with FFprobe and, only when necessary,
rewrites it as an editor-friendly MP4:

* H.264 video is stream-copied (no quality loss, fast).
* Other video codecs are transcoded to H.264/yuv420p.
* AAC/MP3 audio is stream-copied; anything else (Opus, Vorbis, ...) becomes AAC.

When transcoding is unnecessary the original path is returned untouched.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Callable

from ..logging_setup import get_logger
from ..paths import ffmpeg_path, ffprobe_path

log = get_logger("editor")

_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_EDITOR_VIDEO_CODECS = {"h264"}
_EDITOR_AUDIO_CODECS = {"aac", "mp3"}


class EditorCompatCancelled(Exception):
    """Raised when the user cancels while a compatibility rewrite is running."""


def probe_media(path: str | Path, ffprobe: str | None = None) -> dict | None:
    """Return a small codec summary, or ``None`` when probing is unavailable."""
    executable = ffprobe or ffprobe_path()
    if not executable:
        return None
    command = [
        str(executable),
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,codec_name:stream_disposition=attached_pic:format=format_name",
        "-of",
        "json",
        str(path),
    ]
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
            creationflags=_CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError) as exc:  # noqa: BLE001 - best effort
        log.warning("FFprobe failed for %s: %s", path, exc)
        return None
    if result.returncode != 0:
        log.warning("FFprobe returned %s for %s: %s", result.returncode, path, result.stderr.strip())
        return None
    try:
        payload = json.loads(result.stdout or "{}")
    except json.JSONDecodeError:
        return None

    video_codec = ""
    audio_codec = ""
    for stream in payload.get("streams") or []:
        if not isinstance(stream, dict):
            continue
        disposition = stream.get("disposition") or {}
        if disposition.get("attached_pic"):
            continue
        kind = stream.get("codec_type")
        codec = str(stream.get("codec_name") or "").lower()
        if kind == "video" and not video_codec:
            video_codec = codec
        elif kind == "audio" and not audio_codec:
            audio_codec = codec
    return {
        "video_codec": video_codec,
        "audio_codec": audio_codec,
        "has_video": bool(video_codec),
        "has_audio": bool(audio_codec),
        "format": str((payload.get("format") or {}).get("format_name") or "").lower(),
    }


def is_editor_compatible(probe: dict) -> bool:
    """True when the file already uses an editor-friendly codec combination."""
    if not probe.get("has_video"):
        # Audio-only files are handled by the normal audio pipeline.
        return True
    if str(probe.get("video_codec") or "").lower() not in _EDITOR_VIDEO_CODECS:
        return False
    if probe.get("has_audio") and str(probe.get("audio_codec") or "").lower() not in _EDITOR_AUDIO_CODECS:
        return False
    return True


def build_compat_command(
    ffmpeg: str | Path,
    source: str | Path,
    target: str | Path,
    probe: dict,
) -> list[str]:
    """Build the FFmpeg command that rewrites *source* into an editor-friendly MP4."""
    video_codec = str(probe.get("video_codec") or "").lower()
    audio_codec = str(probe.get("audio_codec") or "").lower()
    command = [
        str(ffmpeg),
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(source),
        "-map",
        "0:v:0",
    ]
    if video_codec in _EDITOR_VIDEO_CODECS:
        command += ["-c:v", "copy"]
    else:
        # yuv420p is the pixel format every editing program understands.
        command += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]

    if probe.get("has_audio"):
        command += ["-map", "0:a:0?"]
        if audio_codec in _EDITOR_AUDIO_CODECS:
            command += ["-c:a", "copy"]
        else:
            command += ["-c:a", "aac", "-b:a", "192k"]
    else:
        command += ["-an"]

    command += ["-movflags", "+faststart", "-sn", "-dn", str(target)]
    return command


def _run_ffmpeg(command: list[str], should_cancel: Callable[[], bool] | None) -> tuple[int, str]:
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=_CREATE_NO_WINDOW,
    )
    while True:
        try:
            _stdout, stderr = process.communicate(timeout=0.5)
            return process.returncode or 0, stderr or ""
        except subprocess.TimeoutExpired:
            if should_cancel is not None and should_cancel():
                process.kill()
                process.communicate()
                raise EditorCompatCancelled() from None


def ensure_editor_compatible(
    path: str | Path,
    *,
    ffmpeg: str | None = None,
    ffprobe: str | None = None,
    on_status: Callable[[str], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> str:
    """Return a path that opens correctly in editing software.

    The original file is rewritten only when its codecs are unsuitable.  Any
    failure leaves the downloaded file untouched instead of breaking a
    successful download.
    """
    source = Path(path)
    if not source.is_file() or source.stat().st_size <= 0:
        return str(source)

    executable = ffmpeg or ffmpeg_path()
    prober = ffprobe or ffprobe_path()
    if not executable or not prober:
        return str(source)

    probe = probe_media(source, prober)
    if probe is None or is_editor_compatible(probe):
        return str(source)

    if on_status is not None:
        on_status("جارٍ تجهيز الملف لبرامج المونتاج (H.264/AAC)…")

    if source.suffix.lower() == ".mp4":
        final = source
        temporary = source.with_name(f"{source.stem}.compat.tmp.mp4")
    else:
        final = source.with_suffix(".mp4")
        temporary = final.with_name(f"{final.stem}.compat.tmp.mp4")

    command = build_compat_command(executable, source, temporary, probe)
    log.info(
        "Converting for editor compatibility: %s (%s/%s -> mp4)",
        source.name,
        probe.get("video_codec") or "?",
        probe.get("audio_codec") or "none",
    )
    try:
        return_code, stderr = _run_ffmpeg(command, should_cancel)
        if return_code != 0 or not temporary.is_file() or temporary.stat().st_size <= 0:
            log.warning("Editor compatibility rewrite failed for %s: %s", source, stderr.strip())
            temporary.unlink(missing_ok=True)
            return str(source)
        os.replace(temporary, final)
        if final != source:
            try:
                source.unlink()
            except OSError:
                log.warning("Could not remove original file %s after conversion", source)
        log.info("Editor-compatible file ready: %s", final)
        return str(final)
    except EditorCompatCancelled:
        temporary.unlink(missing_ok=True)
        raise
    except OSError as exc:
        log.warning("Editor compatibility rewrite failed for %s: %s", source, exc)
        temporary.unlink(missing_ok=True)
        return str(source)
