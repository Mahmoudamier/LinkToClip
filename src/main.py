"""LinkToClip_Windows entry point."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly from source: python src/main.py
sys.path.insert(0, str(Path(__file__).resolve().parent))


def _prepare_windows_icon_identity(version: str) -> None:
    """Force Windows to use the current icon instead of a cached taskbar image."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        shell32 = ctypes.windll.shell32
        set_app_id = shell32.SetCurrentProcessExplicitAppUserModelID
        set_app_id.argtypes = [ctypes.c_wchar_p]
        set_app_id.restype = ctypes.c_long
        # A versioned AppUserModelID makes Windows treat this build as a new app.
        set_app_id(f"LinkToClip.Windows.{version}")

        # Ask Explorer to refresh cached file-type / application icons.
        notify = shell32.SHChangeNotify
        notify.argtypes = [
            ctypes.c_long,
            ctypes.c_uint,
            ctypes.c_void_p,
            ctypes.c_void_p,
        ]
        notify.restype = None
        SHCNE_ASSOCCHANGED = 0x08000000
        SHCNF_IDLIST = 0x0000
        notify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, None, None)
    except Exception:  # noqa: BLE001 - icon refresh is cosmetic only
        pass


def main() -> int:
    from PySide6.QtWidgets import QApplication, QMessageBox

    from app.constants import APP_DISPLAY_NAME, APP_ORG, APP_VERSION
    from app.logging_setup import setup_logging
    from app.paths import ffmpeg_path
    from app.ui.icons import app_window_icon
    from app.ui.main_window import MainWindow

    log = setup_logging()
    try:
        import yt_dlp  # noqa: F401 - verify bundled dependency at startup
    except ImportError:
        app = QApplication(sys.argv)
        QMessageBox.critical(None, APP_DISPLAY_NAME, "yt-dlp غير موجود. أعد تثبيت LinkToClip.")
        return 1

    _prepare_windows_icon_identity(APP_VERSION)

    QApplication.setApplicationName(APP_DISPLAY_NAME)
    QApplication.setOrganizationName(APP_ORG)
    QApplication.setApplicationVersion(APP_VERSION)
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    QApplication.setWindowIcon(app_window_icon())

    window = MainWindow()
    window.show()
    log.info("Main window shown (version %s)", APP_VERSION)
    log.info("FFmpeg: %s", ffmpeg_path() or "NOT FOUND")
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
