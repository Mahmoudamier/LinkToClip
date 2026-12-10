"""Vector icons plus the supplied LinkToClip logo as the application identity."""

from __future__ import annotations

import sys
from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)

from ..models import Platform
from ..paths import assets_dir
from .theme import BRAND, LIGHT

_SIZE = 24
_DPR = 2
_DEFAULT_ICON_COLOR = LIGHT["muted"]


def _canvas(size: int) -> tuple[QPixmap, QPainter]:
    pix = QPixmap(size * _DPR, size * _DPR)
    pix.setDevicePixelRatio(_DPR)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    return pix, painter


def _finish(pix: QPixmap, painter: QPainter) -> QIcon:
    painter.end()
    return QIcon(pix)


def _pen(painter: QPainter, color: str, width: float = 1.7) -> None:
    painter.setPen(
        QPen(QColor(color), width * _DPR / 2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    )
    painter.setBrush(Qt.NoBrush)


def _stroke_rect(
    painter: QPainter, x, y, w, h, radius, color, width: float = 1.7
) -> None:
    _pen(painter, color, width)
    painter.drawRoundedRect(QRectF(x, y, w, h), radius, radius)


@lru_cache(maxsize=128)
def icon(name: str, color: str = _DEFAULT_ICON_COLOR, size: int = _SIZE) -> QIcon:
    pix, p = _canvas(size)
    s = size
    u = s / 24.0
    p.scale(u, u)
    c = color

    if name == "home":
        _pen(p, c, 1.8)
        p.drawLine(4, 11, 12, 4)
        p.drawLine(12, 4, 20, 11)
        p.drawLine(6, 10, 6, 20)
        p.drawLine(18, 10, 18, 20)
        p.drawLine(6, 20, 18, 20)
        p.drawLine(10, 20, 10, 14)
        p.drawLine(14, 20, 14, 14)
    elif name == "download":
        _pen(p, c, 1.8)
        p.drawLine(12, 3, 12, 15)
        p.drawLine(7, 11, 12, 16)
        p.drawLine(17, 11, 12, 16)
        p.drawLine(4, 19, 20, 19)
    elif name == "settings":
        _pen(p, c, 1.7)
        for y in (7, 12, 17):
            p.drawLine(4, y, 20, y)
        p.setBrush(QBrush(QColor(c)))
        p.setPen(Qt.NoPen)
        for x, y in ((9, 7), (16, 12), (7, 17)):
            p.drawEllipse(QPointF(x, y), 2.2, 2.2)
    elif name == "paste":
        _stroke_rect(p, 6, 5, 13, 16, 2.5, c)
        p.setBrush(QBrush(QColor(c)))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(9, 3, 7, 4), 1.5, 1.5)
        _pen(p, c, 1.5)
        p.drawLine(9, 12, 16, 12)
        p.drawLine(9, 16, 14, 16)
    elif name == "analyze":
        _pen(p, c, 1.8)
        p.drawEllipse(QPointF(10.5, 10.5), 6.5, 6.5)
        p.drawLine(15.5, 15.5, 21, 21)
    elif name == "folder":
        _pen(p, c, 1.7)
        path = QPainterPath()
        path.moveTo(3, 7)
        path.lineTo(9, 7)
        path.lineTo(11, 9.5)
        path.lineTo(21, 9.5)
        path.lineTo(21, 19)
        path.lineTo(3, 19)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "open":
        _pen(p, c, 1.7)
        p.drawRoundedRect(QRectF(4, 5, 10, 14), 2, 2)
        p.drawLine(14, 12, 21, 12)
        p.drawLine(17, 9, 21, 12)
        p.drawLine(17, 15, 21, 12)
    elif name == "check":
        _pen(p, c, 2.4)
        p.drawLine(4, 12, 10, 18)
        p.drawLine(10, 18, 20, 6)
    elif name == "close":
        _pen(p, c, 1.9)
        p.drawLine(6, 6, 18, 18)
        p.drawLine(18, 6, 6, 18)
    elif name == "refresh":
        _pen(p, c, 1.8)
        p.drawArc(QRectF(4, 4, 16, 16), 40, 290)
        p.drawLine(17, 2, 17, 8)
        p.drawLine(17, 8, 11, 8)
    elif name == "pause":
        p.setBrush(QBrush(QColor(c)))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(7, 5, 3.5, 14), 1, 1)
        p.drawRoundedRect(QRectF(14, 5, 3.5, 14), 1, 1)
    elif name == "play":
        p.setBrush(QBrush(QColor(c)))
        p.setPen(Qt.NoPen)
        path = QPainterPath()
        path.moveTo(7, 4)
        path.lineTo(20, 12)
        path.lineTo(7, 20)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "music":
        _pen(p, c, 1.8)
        p.drawEllipse(QPointF(7, 17), 2.6, 2.2)
        p.drawEllipse(QPointF(17, 15), 2.6, 2.2)
        p.drawLine(9.5, 17, 9.5, 6)
        p.drawLine(19.5, 15, 19.5, 4)
        p.drawLine(9.5, 6, 19.5, 4)
    elif name == "video":
        _stroke_rect(p, 3, 5, 18, 14, 2.5, c)
        p.setBrush(QBrush(QColor(c)))
        p.setPen(Qt.NoPen)
        path = QPainterPath()
        path.moveTo(10, 9)
        path.lineTo(16, 12)
        path.lineTo(10, 15)
        path.closeSubpath()
        p.drawPath(path)
    elif name == "link":
        _pen(p, c, 1.8)
        p.drawArc(QRectF(3, 8, 10, 8), 90, 180)
        p.drawArc(QRectF(11, 8, 10, 8), -90, 180)
        p.drawLine(8, 12, 16, 12)
    elif name == "info":
        _pen(p, c, 1.6)
        p.drawEllipse(QPointF(12, 12), 9, 9)
        p.drawLine(12, 11, 12, 17)
        p.setBrush(QBrush(QColor(c)))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(12, 7.5), 1.1, 1.1)
    elif name == "more":
        p.setBrush(QBrush(QColor(c)))
        p.setPen(Qt.NoPen)
        for x in (6, 12, 18):
            p.drawEllipse(QPointF(x, 12), 1.5, 1.5)
    elif name == "trash":
        _pen(p, c, 1.7)
        p.drawLine(5, 7, 19, 7)
        p.drawLine(9, 7, 9, 5)
        p.drawLine(15, 7, 15, 5)
        p.drawRoundedRect(QRectF(7, 7, 10, 13), 1.6, 1.6)
        p.drawLine(10, 11, 10, 16)
        p.drawLine(14, 11, 14, 16)
    elif name == "back":
        _pen(p, c, 1.8)
        p.drawLine(12, 4, 4, 12)
        p.drawLine(4, 12, 12, 20)
        p.drawLine(4, 12, 20, 12)
    else:
        _pen(p, c, 1.6)
        p.drawEllipse(QPointF(12, 12), 8, 8)

    return _finish(pix, p)


@lru_cache(maxsize=64)
def platform_badge_icon(key: str, size: int = 24) -> QIcon:
    label = Platform.BADGE.get(key, "?")
    color = Platform.COLORS.get(key, BRAND["blue"])
    pix, p = _canvas(size)
    u = size / 24.0
    p.scale(u, u)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(QColor(color)))
    p.drawRoundedRect(QRectF(1, 1, 22, 22), 6, 6)
    font = QFont("Segoe UI", 8, QFont.Bold)
    font.setPixelSize(10)
    p.setFont(font)
    p.setPen(QColor("#FFFFFF"))
    p.drawText(QRectF(1, 1, 22, 22), Qt.AlignmentFlag.AlignCenter, label)
    return _finish(pix, p)


def logo_pixmap(width: int, height: int) -> QPixmap:
    """Return the transparent logo mark scaled to fit without recolouring."""
    for filename in ("logo.png", "logo_transparent.png", "logo.jpg"):
        source = QPixmap(str(assets_dir() / filename))
        if not source.isNull():
            return source.scaled(
                width,
                height,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )

    # Fallback only if the asset is missing from a broken portable package.
    pix, p = _canvas(max(width, height))
    u = max(width, height) / 32.0
    p.scale(u, u)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(QColor(BRAND["navy"])))
    p.drawRoundedRect(QRectF(0, 0, 32, 32), 9, 9)
    _pen(p, BRAND["cyan"], 2.2)
    p.drawArc(QRectF(5, 11, 13, 10), 90, 180)
    p.drawArc(QRectF(14, 11, 13, 10), -90, 180)
    p.drawLine(10, 16, 22, 16)
    painter = p
    painter.end()
    return pix.scaled(
        width,
        height,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


@lru_cache(maxsize=16)
def logo_icon(size: int = 32) -> QIcon:
    return QIcon(logo_pixmap(size, size))


@lru_cache(maxsize=4)
def app_window_icon() -> QIcon:
    """Use the multi-resolution ICO for the window and the Windows taskbar.

    macOS and Linux get the brand logo instead: the docker/menu bar renders the
    PNG artwork more faithfully, and Qt cannot use ICO for the macOS dock.
    """
    if sys.platform != "win32":
        return logo_icon(128)
    path = assets_dir() / "app.ico"
    windows_icon = QIcon(str(path)) if path.is_file() else QIcon()
    return windows_icon if not windows_icon.isNull() else logo_icon(48)


def muted_icon(name: str, size: int = _SIZE) -> QIcon:
    return icon(name, LIGHT["muted"], size)
