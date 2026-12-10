"""LinkToClip brand design system: calm Arabic-first light and dark themes."""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette

from ..paths import assets_dir

# Calm sea-glass palette: a softer echo of the logo's blue/cyan identity.
BRAND = {
    "navy": "#17252A",
    "dark_navy": "#1A2428",
    "cyan": "#4FD1C5",
    "blue": "#0E7490",
    "indigo": "#3B82A6",
    "purple": "#6C6BB0",
}

ARABIC_FONTS = [
    "Tajawal",
    "IBM Plex Sans Arabic",
    "Noto Sans Arabic",
    "Segoe UI",
    "Segoe UI Variable Text",
    "Tahoma",
]

# Bundled Arabic typeface: clean, widely used and readable at small sizes.
BUNDLED_FONT_FILES = (
    "Tajawal-Regular.ttf",
    "Tajawal-Medium.ttf",
    "Tajawal-Bold.ttf",
)

_FONT_FAMILIES: list[str] | None = None


def load_application_fonts() -> list[str]:
    """Register the bundled Tajawal faces with Qt and return their family names."""
    global _FONT_FAMILIES
    if _FONT_FAMILIES is not None:
        return _FONT_FAMILIES

    from PySide6.QtWidgets import QApplication

    if QApplication.instance() is None:
        # Qt needs an application instance before fonts can be registered.
        return ["Tajawal", *ARABIC_FONTS]

    families: list[str] = []
    font_dir = assets_dir() / "fonts"
    for name in BUNDLED_FONT_FILES:
        path = font_dir / name
        if not path.is_file():
            continue
        font_id = QFontDatabase.addApplicationFont(str(path))
        if font_id >= 0:
            families.extend(QFontDatabase.applicationFontFamilies(font_id))

    _FONT_FAMILIES = list(dict.fromkeys(families)) or ["Tajawal"]
    return _FONT_FAMILIES


def arabic_font_families() -> list[str]:
    """Font stack used by every widget, with the bundled Arabic font first."""
    return list(dict.fromkeys([*load_application_fonts(), *ARABIC_FONTS]))

LIGHT = {
    "window": "#F6F8F7",
    "surface": "#FFFFFF",
    "surface_alt": "#EEF3F1",
    "surface_hover": "#E4F0ED",
    "border": "#DCE6E3",
    "border_strong": "#B9CCC7",
    "text": BRAND["navy"],
    "muted": "#62747A",
    "accent": BRAND["blue"],
    "accent_hover": "#0B6078",
    "accent_text": "#FFFFFF",
    "accent_soft": "#E5F3F1",
    "success": "#157F65",
    "success_soft": "#E7F5EF",
    "danger": "#B4474F",
    "danger_soft": "#FAECEE",
    "warning": "#8A6100",
    "shadow": "#D6E2DE",
}

DARK = {
    "window": "#11181B",
    "surface": BRAND["dark_navy"],
    "surface_alt": "#223036",
    "surface_hover": "#2A3A41",
    "border": "#304248",
    "border_strong": "#455D64",
    "text": "#E8F1F1",
    "muted": "#A8B9B9",
    "accent": BRAND["cyan"],
    "accent_hover": "#74E3D9",
    "accent_text": "#0B1D20",
    "accent_soft": "#1A3B3C",
    "success": "#6FD3A8",
    "success_soft": "#17372F",
    "danger": "#F29098",
    "danger_soft": "#3E2529",
    "warning": "#E8BE75",
    "shadow": "#0A1012",
}


def system_is_light() -> bool:
    """Detect the OS light/dark preference.

    Windows keeps reading the registry exactly as before; macOS and Linux use
    their native settings with a safe "light" fallback.
    """
    try:
        if sys.platform == "darwin":
            import subprocess

            result = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True,
                text=True,
                timeout=2,
            )
            return "dark" not in (result.stdout or "").lower()

        if sys.platform.startswith("linux"):
            import subprocess

            result = subprocess.run(
                ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                capture_output=True,
                text=True,
                timeout=2,
            )
            scheme = (result.stdout or "").lower()
            if "dark" in scheme:
                return False
            if "default" in scheme or "light" in scheme:
                return True
            gtk_theme = (os.environ.get("GTK_THEME") or "").lower()
            return "dark" not in gtk_theme

        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        )
        value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
        winreg.CloseKey(key)
        return bool(value)
    except Exception:  # noqa: BLE001 - non-Windows or missing key -> light
        return True


def resolve_theme(setting: str) -> str:
    if setting == "light":
        return "light"
    if setting == "dark":
        return "dark"
    return "light" if system_is_light() else "dark"


def build_palette(theme: str) -> QPalette:
    c = LIGHT if theme == "light" else DARK
    p = QPalette()
    p.setColor(QPalette.Window, QColor(c["window"]))
    p.setColor(QPalette.WindowText, QColor(c["text"]))
    p.setColor(QPalette.Base, QColor(c["surface"]))
    p.setColor(QPalette.AlternateBase, QColor(c["surface_alt"]))
    p.setColor(QPalette.Text, QColor(c["text"]))
    p.setColor(QPalette.Button, QColor(c["surface"]))
    p.setColor(QPalette.ButtonText, QColor(c["text"]))
    p.setColor(QPalette.Highlight, QColor(c["accent"]))
    p.setColor(QPalette.HighlightedText, QColor(c["accent_text"]))
    p.setColor(QPalette.PlaceholderText, QColor(c["muted"]))
    p.setColor(QPalette.ToolTipBase, QColor(c["surface"]))
    p.setColor(QPalette.ToolTipText, QColor(c["text"]))
    p.setColor(QPalette.Link, QColor(c["accent"]))
    p.setColor(QPalette.Disabled, QPalette.Text, QColor(c["muted"]))
    p.setColor(QPalette.Disabled, QPalette.WindowText, QColor(c["muted"]))
    p.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(c["muted"]))
    return p


def apply_theme(setting: str, window=None) -> None:
    """Apply an RTL-aware palette, Arabic font stack and stylesheet."""
    from PySide6.QtWidgets import QApplication, QStyleFactory

    resolved = resolve_theme(setting)
    app = QApplication.instance()
    if app is None:
        return
    fusion = QStyleFactory.create("Fusion")
    if fusion:
        app.setStyle(fusion)

    families = arabic_font_families()
    font = QFont()
    try:
        font.setFamilies(families)
    except AttributeError:  # pragma: no cover - older PySide6 builds
        font.setFamily(families[0] if families else "Segoe UI")
    font.setPointSize(10)
    app.setFont(font)

    if hasattr(app, "setLayoutDirection"):
        app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    app.setPalette(build_palette(resolved))
    app.setStyleSheet(build_stylesheet(resolved))
    if window is not None:
        window.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        window.style().polish(window)


def build_stylesheet(theme: str) -> str:
    c = LIGHT if theme == "light" else DARK
    font_stack = ', '.join(f'"{name}"' for name in arabic_font_families())
    gradient = (
        f"qlineargradient(x1:0, y1:0, x2:1, y2:0, "
        f"stop:0 {BRAND['cyan']}, stop:1 {BRAND['blue']})"
        if theme == "light"
        else f"qlineargradient(x1:0, y1:0, x2:1, y2:0, "
        f"stop:0 {BRAND['cyan']}, stop:1 {BRAND['indigo']})"
    )
    return f"""
    * {{ font-family: {font_stack}; font-size: 13px; }}
    QMainWindow, QWidget#Root {{ background: {c['window']}; color: {c['text']}; }}

    QWidget#TopBar {{
        background: {c['surface']};
        border-bottom: 1px solid {c['border']};
    }}
    QLabel#Brand {{ font-size: 16px; font-weight: 700; color: {c['text']}; }}
    QLabel#BrandHint {{ font-size: 11px; color: {c['muted']}; }}
    QLabel#Heading {{ font-size: 27px; font-weight: 700; color: {c['text']}; }}
    QLabel#SubHeading {{ font-size: 14px; font-weight: 600; color: {c['text']}; }}
    QLabel#Title {{ font-size: 14px; font-weight: 600; color: {c['text']}; }}
    QLabel#Muted, QLabel#Hint {{ color: {c['muted']}; font-size: 12px; }}
    QLabel#HeadingMuted {{ color: {c['muted']}; font-size: 13px; }}
    QLabel#Success {{ color: {c['success']}; font-weight: 600; }}
    QLabel#Error {{ color: {c['danger']}; }}
    QLabel#QuietLink {{ color: {c['accent']}; font-size: 12px; }}
    QLabel#Badge {{
        color: {c['accent']}; background: {c['accent_soft']};
        border: 1px solid {c['border']}; border-radius: 10px;
        padding: 3px 10px; font-size: 11px; font-weight: 600;
    }}
    QLabel#StatusPill, QLabel#StatusActive, QLabel#StatusDone, QLabel#StatusError {{
        color: {c['muted']}; background: {c['surface_alt']};
        border-radius: 9px; padding: 3px 10px; font-size: 11px; font-weight: 700;
    }}
    QLabel#StatusActive {{ color: {c['accent']}; background: {c['accent_soft']}; }}
    QLabel#StatusDone {{ color: {c['success']}; background: {c['success_soft']}; }}
    QLabel#StatusError {{ color: {c['danger']}; background: {c['danger_soft']}; }}
    QLabel#Best {{
        color: {c['accent']}; background: {c['accent_soft']};
        border-radius: 7px; padding: 2px 8px; font-size: 10px; font-weight: 700;
    }}
    QLabel#Thumb {{
        background: {c['surface_alt']};
        border: 1px solid {c['border']}; border-radius: 10px;
    }}

    QLineEdit, QComboBox, QSpinBox {{
        background: {c['surface']}; color: {c['text']};
        border: 1px solid {c['border']}; border-radius: 10px;
        padding: 10px 13px; min-height: 22px;
        selection-background-color: {c['accent']};
        selection-color: {c['accent_text']};
    }}
    QLineEdit:hover, QComboBox:hover, QSpinBox:hover {{ border-color: {c['border_strong']}; }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
        border: 1px solid {c['accent']};
        background: {c['surface']};
    }}
    QComboBox::drop-down {{ border: none; width: 26px; }}
    QComboBox::down-arrow {{ image: none; border-left: 5px solid transparent; border-right: 5px solid transparent; border-top: 5px solid {c['muted']}; }}

    QPushButton {{
        background: {c['surface']}; color: {c['text']};
        border: 1px solid {c['border']}; border-radius: 10px;
        padding: 8px 15px; min-height: 20px;
    }}
    QPushButton:hover {{ background: {c['surface_hover']}; border-color: {c['border_strong']}; }}
    QPushButton:pressed {{ background: {c['surface_alt']}; }}
    QPushButton:disabled {{ color: {c['muted']}; background: {c['surface_alt']}; border-color: {c['border']}; }}
    QPushButton#Accent {{
        background: {c['accent']}; color: {c['accent_text']};
        border: 1px solid {c['accent']}; font-weight: 700;
        padding: 11px 24px; min-height: 22px; border-radius: 11px;
    }}
    QPushButton#Accent:hover {{ background: {c['accent_hover']}; border-color: {c['accent_hover']}; }}
    QPushButton#Accent:disabled {{ background: {c['surface_alt']}; border-color: {c['border']}; color: {c['muted']}; }}
    QPushButton#NewDownload {{
        background: {c['accent_soft']}; color: {c['accent']};
        border: 1px solid {c['accent']}; border-radius: 10px;
        padding: 7px 14px; min-height: 20px; font-weight: 700;
    }}
    QPushButton#NewDownload:hover {{ background: {c['accent']}; color: {c['accent_text']}; }}
    QPushButton#NewDownload:pressed {{ background: {c['accent_hover']}; color: {c['accent_text']}; }}
    QPushButton#Quiet {{
        border: none; background: transparent; color: {c['accent']};
        padding: 6px 9px; font-weight: 600;
    }}
    QPushButton#Quiet:hover {{ background: {c['accent_soft']}; }}
    QPushButton#Danger {{ color: {c['danger']}; border-color: {c['border']}; background: {c['surface']}; }}
    QPushButton#Danger:hover {{ background: {c['danger_soft']}; border-color: {c['danger']}; }}

    QToolButton {{
        background: transparent; color: {c['muted']}; border: none;
        border-radius: 9px; padding: 9px 13px; font-size: 13px;
    }}
    QToolButton:hover {{ background: {c['surface_hover']}; color: {c['text']}; }}
    QToolButton#Nav {{
        color: {c['muted']}; background: transparent;
        padding: 10px 16px; border-radius: 9px; font-weight: 600;
    }}
    QToolButton#Nav:hover {{ background: {c['surface_alt']}; color: {c['text']}; }}
    QToolButton#NavActive {{
        color: {c['accent']}; background: {c['accent_soft']};
        padding: 10px 16px; border-radius: 9px; font-weight: 700;
    }}
    QToolButton#Mode {{
        background: {c['surface']}; color: {c['muted']};
        border: 1px solid {c['border']}; border-radius: 10px;
        padding: 9px 22px; min-width: 92px; font-weight: 600;
    }}
    QToolButton#Mode:hover {{ background: {c['surface_hover']}; color: {c['text']}; }}
    QToolButton#ModeActive {{
        background: {c['accent_soft']}; color: {c['accent']};
        border: 1px solid {c['accent']}; border-radius: 10px;
        padding: 9px 22px; min-width: 92px; font-weight: 700;
    }}
    QToolButton#IconAction {{
        background: transparent; color: {c['muted']};
        border: 1px solid transparent; border-radius: 8px; padding: 5px;
    }}
    QToolButton#IconAction:hover {{ background: {c['surface_hover']}; color: {c['accent']}; border-color: {c['border']}; }}
    QToolButton#Filter {{
        background: transparent; color: {c['muted']}; border-radius: 9px;
        padding: 7px 15px; font-weight: 600;
    }}
    QToolButton#Filter:hover {{ background: {c['surface_alt']}; color: {c['text']}; }}
    QToolButton#FilterActive {{
        background: {c['accent_soft']}; color: {c['accent']};
        border-radius: 9px; padding: 7px 15px; font-weight: 700;
    }}

    QFrame#Card, QFrame#Panel, QFrame#SettingsSection, QFrame#Toolbar {{
        background: {c['surface']};
        border: 1px solid {c['border']}; border-radius: 14px;
    }}
    QFrame#Toolbar {{ background: {c['surface_alt']}; border-radius: 12px; }}
    QFrame#SettingRow {{
        background: {c['surface_alt']};
        border: 1px solid {c['border']}; border-radius: 11px;
    }}
    QFrame#Hero {{
        background: {c['surface']};
        border: 1px solid {c['border']}; border-radius: 16px;
    }}
    QFrame#Separator {{ background: {c['border']}; max-height: 1px; min-height: 1px; border: none; }}
    QFrame#QualityRow {{
        background: {c['surface']}; border: 1px solid {c['border']};
        border-radius: 10px;
    }}
    QFrame#QualityRow:hover {{ background: {c['surface_hover']}; border-color: {c['border_strong']}; }}
    QFrame#QualityRow[selected="true"] {{
        background: {c['accent_soft']}; border-color: {c['accent']};
    }}
    QRadioButton {{ color: {c['text']}; spacing: 8px; }}
    QRadioButton:checked {{ color: {c['accent']}; }}
    QCheckBox {{ color: {c['text']}; spacing: 8px; }}
    QCheckBox::indicator:checked {{ background: {c['accent']}; border: 1px solid {c['accent']}; }}

    QProgressBar {{
        background: {c['surface_alt']}; border: none; border-radius: 6px;
        height: 8px; text-align: center; color: transparent;
    }}
    QProgressBar::chunk {{ background: {gradient}; border-radius: 6px; }}

    QScrollArea {{ background: transparent; border: none; }}
    QScrollBar:vertical {{ background: transparent; width: 9px; margin: 2px 0 2px 0; }}
    QScrollBar::handle:vertical {{ background: {c['border_strong']}; border-radius: 4px; min-height: 34px; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{ height: 0; background: transparent; }}
    QScrollBar::handle:horizontal {{ background: transparent; }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}

    QStatusBar {{ background: {c['surface']}; color: {c['muted']}; border-top: 1px solid {c['border']}; }}
    QStatusBar QLabel {{ color: {c['muted']}; font-size: 11px; }}
    QToolTip {{
        background: {c['surface']}; color: {c['text']};
        border: 1px solid {c['border']}; border-radius: 8px; padding: 6px;
    }}
    QMenu {{
        background: {c['surface']}; color: {c['text']};
        border: 1px solid {c['border']}; border-radius: 10px; padding: 5px;
    }}
    QMenu::item {{ padding: 7px 28px 7px 12px; border-radius: 6px; }}
    QMenu::item:selected {{ background: {c['surface_hover']}; color: {c['accent']}; }}
    QMenu::separator {{ height: 1px; background: {c['border']}; margin: 4px 8px; }}
    """
