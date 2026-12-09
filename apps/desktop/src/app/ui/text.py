"""Arabic presentation helpers for technical metadata and statuses."""

from __future__ import annotations

from ..constants import (
    STATUS_CANCELLED,
    STATUS_COMPLETED,
    STATUS_FAILED,
    STATUS_PAUSED,
    STATUS_QUEUED,
)


_STATUS_LABELS = {
    STATUS_QUEUED: "في الانتظار",
    STATUS_PAUSED: "موقوف مؤقتًا",
    STATUS_COMPLETED: "مكتمل",
    STATUS_FAILED: "فاشل",
    STATUS_CANCELLED: "متوقف",
}

_MODE_LABELS = {"video": "فيديو", "audio": "صوت"}

_DETAIL_REPLACEMENTS = (
    ("extracted from video", "مستخرج من الفيديو"),
    ("HD source", "مصدر HD"),
    ("SD source", "مصدر SD"),
    ("merged", "مدموج"),
    ("converted", "مُحوَّل"),
    ("source", "المصدر"),
)


def ar_status(record) -> str:
    return _STATUS_LABELS.get(getattr(record, "status", ""), "جارٍ التحميل")


def ar_mode(mode: str) -> str:
    return _MODE_LABELS.get(mode, "فيديو")


def ar_count(count: int) -> str:
    if count == 1:
        return "عنصر واحد"
    if count == 2:
        return "عنصران"
    if 3 <= count <= 10:
        return f"{count} عناصر"
    return f"{count} عنصرًا"


def ar_quality_text(label: str) -> str:
    value = str(label or "")
    if value == "Source":
        return "المصدر"
    if value == "Source audio":
        return "صوت المصدر"
    return value


def ar_quality_label(option) -> str:
    return ar_quality_text(getattr(option, "label", ""))


def ar_quality_detail(detail: str | None) -> str:
    value = str(detail or "")
    for english, arabic in _DETAIL_REPLACEMENTS:
        value = value.replace(english, arabic)
    return value


def elide_text(text: str, limit: int = 64) -> str:
    value = str(text or "")
    if len(value) <= limit:
        return value
    return value[: max(1, limit - 1)].rstrip() + "…"
