"""Platform detection and URL normalisation.

No network access happens here — detection is purely local and instant.
Share text copied from mobile apps (words/emoji around the URL) is accepted.
"""

from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .models import Platform


_TRACKING_PREFIXES = ("utm_", "fbclid", "gclid", "igshid", "mc_cid", "mc_eid", "ref", "ref_src")

# Accept a full URL or a bare domain anywhere in pasted text.  Stop at
# whitespace/quotes so emojis and surrounding words are ignored.
_URL_RE = re.compile(
    r"(?:https?://|\b(?:www\.|m\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/|\b))[^\s<>\"']+",
    re.IGNORECASE,
)
_TRAILING_PUNCTUATION = ".,;:!?،؛。！？、)]}>'`"
_ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\ufeff"), None)


def _extract_candidate(raw: str) -> str:
    """Pull the first URL-like token out of arbitrary pasted text."""
    text = raw.strip().strip("<>\"'").translate(_ZERO_WIDTH)
    match = _URL_RE.search(text)
    if not match:
        return ""
    candidate = match.group(0).rstrip(_TRAILING_PUNCTUATION)
    if not re.match(r"^https?://", candidate, re.IGNORECASE):
        candidate = "https://" + candidate
    return candidate


def normalize_url(raw: str) -> str:
    """Extract the link, then remove common tracking parameters."""
    candidate = _extract_candidate(raw)
    if not candidate:
        return ""
    parts = urlsplit(candidate)
    host = (parts.hostname or "").lower()
    if not host or "." not in host and host not in {"fb.watch", "youtu.be"}:
        return ""
    # Keep the host exactly as supplied: yt-dlp's TikTok extractor, for example,
    # only accepts www.tiktok.com/... and rejects the bare tiktok.com host.
    try:
        port = parts.port
    except ValueError:
        return ""
    query = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not k.lower().startswith(_TRACKING_PREFIXES)
    ]
    netloc = host + (f":{port}" if port else "")
    return urlunsplit(
        (parts.scheme.lower(), netloc, parts.path.rstrip("/") or "/", urlencode(query), "")
    )


def detect_platform(raw: str) -> str | None:
    """Return a Platform value for a supported URL, or None."""
    url = normalize_url(raw)
    if not url:
        return None
    parts = urlsplit(url)
    host = (parts.hostname or "").lower().removeprefix("www.").removeprefix("m.")

    if host in ("youtube.com", "youtube-nocookie.com", "music.youtube.com", "youtu.be"):
        return Platform.YOUTUBE
    if host in ("facebook.com", "fb.watch", "facebook.io", "fb.com"):
        return Platform.FACEBOOK
    if host in ("instagram.com", "instagr.am"):
        return Platform.INSTAGRAM
    if host == "tiktok.com" or host.endswith(".tiktok.com"):
        return Platform.TIKTOK
    if host in ("soundcloud.com", "on.soundcloud.com", "soundcloud.app.goo.gl", "w.soundcloud.com"):
        return Platform.SOUNDCLOUD
    return None


def is_supported_url(raw: str) -> bool:
    return detect_platform(raw) is not None


def friendly_url_error(raw: str) -> str:
    if not raw.strip():
        return "الصق رابطًا أولًا."
    url = normalize_url(raw)
    if not url or not urlsplit(url).hostname:
        return "لا يبدو أن هذا رابط صالح."
    return (
        "هذا الرابط ليس من منصة مدعومة. يدعم LinkToClip مواقع YouTube و Facebook "
        "و Instagram و TikTok و SoundCloud."
    )
