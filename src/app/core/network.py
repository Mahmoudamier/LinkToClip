"""Resilient yt-dlp networking with an automatic fallback request handler.

Some networks (mobile hotspots, certain ISPs and corporate proxies) handle the
HTTP/2 + browser-impersonation traffic used by curl_cffi poorly.  The result is
an ``HTTP Error 0: OK`` which yt-dlp reports as "Unable to download webpage".
Nothing is actually wrong with the user's connection -- a plain HTTP/1.1
request succeeds on the very same link.

Every analysis/download is therefore attempted with curl_cffi first and then,
on transient network failures, retried with yt-dlp's legacy urllib handler.
This keeps browser impersonation where it helps while never leaving the user
staring at a misleading "check your internet" message.
"""

from __future__ import annotations

import time
from typing import Any

from ..logging_setup import get_logger

log = get_logger("network")

try:
    from yt_dlp import YoutubeDL
except ImportError:  # pragma: no cover - guarded at startup
    YoutubeDL = None  # type: ignore


_TRANSIENT_MARKERS = (
    "http error 0",
    "unable to download webpage",
    "unable to download json metadata",
    "unable to download video data",
    "connection",
    "timed out",
    "timeout",
    "temporary failure",
    "could not connect",
    "network is unreachable",
    "connection reset",
    "ssl",
    "transport error",
    "eof occurred",
    "incomplete read",
)


def is_transient_error(exc: BaseException) -> bool:
    """True for failures that are worth retrying with another HTTP backend."""
    text = f"{exc} {exc.__class__.__name__}".lower()
    return any(marker in text for marker in _TRANSIENT_MARKERS)


def legacy_handler_options(options: dict) -> dict:
    """Return a copy of *options* that prefers yt-dlp's plain urllib handler."""
    fallback = dict(options)
    compat = list(fallback.get("compat_opts") or [])
    if "prefer-legacy-http-handler" not in compat:
        compat.append("prefer-legacy-http-handler")
    fallback["compat_opts"] = compat
    fallback["socket_timeout"] = max(int(fallback.get("socket_timeout") or 20), 30)
    fallback["retries"] = max(int(fallback.get("retries") or 3), 5)
    fallback["fragment_retries"] = max(int(fallback.get("fragment_retries") or 3), 5)
    return fallback


def resilient_extract_info(url: str, options: dict, *, attempts: int = 3) -> dict | Any:
    """Analyse *url*, retrying with the legacy handler when the network hiccups."""
    if YoutubeDL is None:  # pragma: no cover - guarded at startup
        raise RuntimeError("yt-dlp غير مثبت. أعد تثبيت LinkToClip.")

    variants = [options, legacy_handler_options(options), legacy_handler_options(options)]
    last_error: BaseException | None = None

    for index, attempt_options in enumerate(variants[: max(1, attempts)]):
        try:
            with YoutubeDL(attempt_options) as ydl:
                return ydl.extract_info(url, download=False)
        except Exception as exc:  # noqa: BLE001 - yt-dlp raises many exception types
            last_error = exc
            if not is_transient_error(exc) or index == len(variants[: max(1, attempts)]) - 1:
                raise
            log.warning(
                "Analysis attempt %s/%s failed for %s (%s); switching HTTP handler",
                index + 1,
                attempts,
                url,
                exc,
            )
            time.sleep(1 + index)

    assert last_error is not None  # pragma: no cover - loop always sets it
    raise last_error


def resilient_download(url: str, options: dict, *, attempts: int = 2) -> None:
    """Download *url*, retrying once through the legacy HTTP handler if needed."""
    if YoutubeDL is None:  # pragma: no cover - guarded at startup
        raise RuntimeError("yt-dlp غير مثبت. أعد تثبيت LinkToClip.")

    variants = [options, legacy_handler_options(options)]
    for index, attempt_options in enumerate(variants[: max(1, attempts)]):
        try:
            with YoutubeDL(attempt_options) as ydl:
                ydl.download([url])
            return
        except Exception as exc:  # noqa: BLE001 - yt-dlp raises many exception types
            if not is_transient_error(exc) or index == len(variants[: max(1, attempts)]) - 1:
                raise
            log.warning(
                "Download attempt %s/%s failed for %s (%s); switching HTTP handler",
                index + 1,
                attempts,
                url,
                exc,
            )
            time.sleep(2 + index)
