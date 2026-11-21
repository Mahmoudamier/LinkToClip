"""Shared yt-dlp option construction (used by analysis and downloads)."""

from __future__ import annotations

from pathlib import Path

from ..logging_setup import YtDlpLogAdapter
from ..paths import cookies_file, ffmpeg_path, ffprobe_path


def make_base_options() -> dict:
    opts = {
        "quiet": True,
        "no_warnings": False,
        "noprogress": True,
        "logger": YtDlpLogAdapter(),
        "socket_timeout": 20,
        "retries": 3,
        "fragment_retries": 3,
        "continuedl": True,
        "noplaylist": False,
        "ignoreerrors": False,
        "extract_flat": False,
    }
    ffmpeg = ffmpeg_path()
    ffprobe = ffprobe_path()
    if ffmpeg and ffprobe:
        opts["ffmpeg_location"] = str(Path(ffmpeg).parent)
    cookies = cookies_file()
    if cookies:
        opts["cookiefile"] = str(cookies)
    return opts


def analysis_options(provider=None, flat_playlist: bool = False) -> dict:
    opts = make_base_options()
    opts["skip_download"] = True
    if flat_playlist:
        opts["extract_flat"] = "in_playlist"
    if provider:
        opts.update(provider.extra_options())
    return opts
