"""GitHub Releases update check.

Network code only -- no Qt imports -- so it can be unit-tested and reused from
the hidden diagnostics switches.  The UI calls :func:`check_for_update` on a
background thread and shows an Arabic dialog when a newer release exists.
"""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable

from .constants import (
    APP_DOWNLOAD_URL,
    APP_NAME,
    APP_RELEASES_API,
    APP_RELEASES_URL,
    APP_UPDATE_ASSET,
    APP_VERSION,
)

_ASSET_NAME = APP_UPDATE_ASSET


class UpdateCheckError(Exception):
    """Raised when the update check cannot be completed."""


@dataclass(frozen=True)
class UpdateInfo:
    current: str
    latest: str
    name: str
    html_url: str
    asset_url: str
    notes: str = ""
    published_at: str = ""

    @property
    def is_newer(self) -> bool:
        return is_newer(self.latest, self.current)


def parse_version(text: str) -> tuple[int, ...]:
    """Turn ``v1.0.4`` / ``1.0.4-beta`` / ``2026.10.26`` into comparable ints."""
    match = re.search(r"(\d+(?:\.\d+)*)", str(text or ""))
    if not match:
        return (0,)
    return tuple(int(part) for part in match.group(1).split("."))


def _has_version(text: str) -> bool:
    return bool(re.search(r"\d", str(text or "")))


def is_newer(latest: str, current: str) -> bool:
    """True when *latest* is a strictly newer version than *current*."""
    left = parse_version(latest)
    right = parse_version(current)
    length = max(len(left), len(right))
    left += (0,) * (length - len(left))
    right += (0,) * (length - len(right))
    return left > right


def _pick_asset(payload: dict) -> str:
    assets = [asset for asset in (payload.get("assets") or []) if isinstance(asset, dict)]
    wanted = _ASSET_NAME.lower()
    for asset in assets:
        if str(asset.get("name") or "").lower() == wanted:
            url = str(asset.get("browser_download_url") or "")
            if url:
                return url

    # Fall back to a file of the same type that belongs to this platform, so a
    # Linux build never offers the Windows ZIP (and vice versa).
    suffix = wanted.rsplit(".", 1)[-1]
    for asset in assets:
        name = str(asset.get("name") or "").lower()
        if not name.endswith("." + suffix):
            continue
        if suffix == "zip" and "windows" in name and "windows" not in wanted:
            continue
        url = str(asset.get("browser_download_url") or "")
        if url:
            return url
    return APP_DOWNLOAD_URL


def update_info_from_payload(payload: dict, current: str = APP_VERSION) -> UpdateInfo:
    """Convert the GitHub ``releases/latest`` JSON into :class:`UpdateInfo`."""
    if not isinstance(payload, dict):
        raise UpdateCheckError("استجابة غير متوقعة من GitHub.")
    tag = str(payload.get("tag_name") or "").strip()
    name = str(payload.get("name") or "").strip()
    latest = tag or name
    if not latest or not _has_version(latest):
        raise UpdateCheckError("لم يُعثر على رقم إصدار في صفحة الإصدارات.")
    return UpdateInfo(
        current=current,
        latest=latest,
        name=name or latest,
        html_url=str(payload.get("html_url") or APP_RELEASES_URL),
        asset_url=_pick_asset(payload),
        notes=str(payload.get("body") or ""),
        published_at=str(payload.get("published_at") or ""),
    )


def _fetch_json(url: str, timeout: float = 15.0) -> dict:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"{APP_NAME}/{APP_VERSION}",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise UpdateCheckError(
                "لم يتم العثور على صفحة الإصدارات على GitHub. تأكد من اتصالك ثم حاول لاحقًا."
            ) from exc
        raise UpdateCheckError(
            f"تعذّر الوصول إلى GitHub (رمز {exc.code}). حاول مرة أخرى بعد قليل."
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UpdateCheckError(
            "تعذّر الاتصال بجيت هب. تحقّق من اتصال الإنترنت ثم حاول مرة أخرى."
        ) from exc
    try:
        return json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise UpdateCheckError("وصلت استجابة غير صالحة من GitHub. حاول مرة أخرى.") from exc


def check_for_update(
    current: str = APP_VERSION,
    *,
    fetch: Callable[..., dict] | None = None,
    timeout: float = 15.0,
) -> UpdateInfo:
    """Return the latest GitHub release, raising :class:`UpdateCheckError` on failure."""
    fetch_json = fetch or _fetch_json
    try:
        payload = fetch_json(APP_RELEASES_API, timeout=timeout)
    except UpdateCheckError:
        raise
    except TypeError:
        # Allow simple test doubles that accept a single positional argument.
        payload = fetch_json(APP_RELEASES_API)
    except Exception as exc:  # noqa: BLE001 - surface one friendly Arabic error
        raise UpdateCheckError(
            "تعذّر التحقق من التحديثات الآن. تحقّق من اتصال الإنترنت ثم حاول مرة أخرى."
        ) from exc
    return update_info_from_payload(payload, current)
