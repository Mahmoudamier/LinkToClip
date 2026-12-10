"""LinkToClip_Windows entry point."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly from source: python src/main.py
sys.path.insert(0, str(Path(__file__).resolve().parent))


def _prepare_ascii_ca_bundle() -> None:
    """Keep curl_cffi's CA bundle on an ASCII-only path.

    PyInstaller stores certifi's cacert.pem inside ``_MEIPASS``.  When the
    portable folder is extracted to a path containing Arabic characters,
    curl_cffi fails to encode that path and every HTTPS request returns the
    misleading ``HTTP Error 0: OK``.  Copying the bundle to a plain ASCII path
    and pointing the standard CA environment variables at it fixes TikTok and
    Instagram downloads from any folder name.
    """
    try:
        import os
        import shutil
        from pathlib import Path

        import certifi

        if sys.platform != "win32":
            # macOS/Linux keep the certifi bundle where it is: paths are UTF-8.
            return

        bundled = Path(certifi.where())
        if not bundled.is_file() or str(bundled).isascii():
            return

        base = Path(os.environ.get("LOCALAPPDATA", "")) / "LinkToClip_Windows"
        if not str(base).isascii():
            base = Path("C:/Users/Public/LinkToClip_Windows")
        base.mkdir(parents=True, exist_ok=True)
        target = base / "cacert.pem"
        shutil.copyfile(bundled, target)
        for name in ("SSL_CERT_FILE", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE"):
            os.environ[name] = str(target)
    except Exception:  # noqa: BLE001 - cosmetic fallback; never block startup
        pass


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


def _check_link(argv: list[str]) -> bool:
    """Hidden diagnostic switch: ``LinkToClip_Windows.exe --check-link URL``.

    Analyses one link without opening the GUI and writes the result to app.log.
    Useful for verifying that a portable copy extracted in any folder can reach
    every supported platform.
    """
    if "--check-link" not in argv:
        return False
    index = argv.index("--check-link")
    url = argv[index + 1] if len(argv) > index + 1 else ""
    from app.core.network import resilient_extract_info
    from app.core.ytdlp_options import analysis_options
    from app.detection import normalize_url
    from app.extraction.registry import detect_provider
    from app.logging_setup import setup_logging

    log = setup_logging()
    if not url:
        log.error("SELFTEST: no URL supplied after --check-link")
        return True
    provider = detect_provider(url)
    if not provider:
        log.error("SELFTEST: unsupported URL %s", url)
        return True
    try:
        info = resilient_extract_info(normalize_url(url), analysis_options(provider))
        log.info(
            "SELFTEST OK platform=%s title=%s formats=%s",
            provider.key,
            (info.get("title") or "")[:80],
            len(info.get("formats") or []),
        )
    except Exception as exc:  # noqa: BLE001 - diagnostic output only
        log.error("SELFTEST FAILED platform=%s error=%s", provider.key, exc)
    return True


def _check_download(argv: list[str]) -> bool:
    """Hidden diagnostic switch: ``--check-download URL`` performs one real download.

    It uses the same editor-friendly selector and compatibility pass as the GUI,
    then logs the final codecs so a frozen build can be verified end-to-end.
    """
    if "--check-download" not in argv:
        return False
    import tempfile
    from pathlib import Path

    from app.core.editor_compat import ensure_editor_compatible, probe_media
    from app.core.network import resilient_download
    from app.core.ytdlp_options import make_base_options
    from app.detection import normalize_url
    from app.extraction.registry import detect_provider
    from app.logging_setup import setup_logging

    log = setup_logging()
    index = argv.index("--check-download")
    url = argv[index + 1] if len(argv) > index + 1 else ""
    provider = detect_provider(url) if url else None
    if not provider:
        log.error("DOWNLOAD SELFTEST: unsupported or missing URL")
        return True
    folder = Path(tempfile.mkdtemp(prefix="linktoclip-check-"))
    opts = make_base_options()
    opts.update(
        {
            "format": (
                "bv*[height<=720][vcodec^=avc1]+ba[acodec^=mp4a]/"
                "bv*[height<=720]+ba[acodec^=mp4a]/"
                "b[height<=720]/best[height<=720]/best"
            ),
            "merge_output_format": "mp4",
            "noplaylist": True,
            "paths": {"home": str(folder)},
            "outtmpl": {"default": "check.%(ext)s"},
        }
    )
    try:
        resilient_download(normalize_url(url), opts)
        files = [
            p
            for p in folder.iterdir()
            if p.is_file() and p.stat().st_size > 0 and not p.name.endswith(".part")
        ]
        if not files:
            log.error("DOWNLOAD SELFTEST FAILED: no file was written")
            return True
        media = max(files, key=lambda p: p.stat().st_size)
        final = ensure_editor_compatible(media, on_status=lambda text: log.info("DOWNLOAD SELFTEST: %s", text))
        probe = probe_media(final) or {}
        log.info(
            "DOWNLOAD SELFTEST OK platform=%s file=%s bytes=%s video=%s audio=%s",
            provider.key,
            Path(final).name,
            Path(final).stat().st_size,
            probe.get("video_codec") or "?",
            probe.get("audio_codec") or "none",
        )
    except Exception as exc:  # noqa: BLE001 - diagnostic output only
        log.error("DOWNLOAD SELFTEST FAILED platform=%s error=%s", provider.key, exc)
    return True


def _check_update(argv: list[str]) -> bool:
    """Hidden diagnostic switch: ``--check-update`` queries GitHub Releases."""
    if "--check-update" not in argv:
        return False
    from app.logging_setup import setup_logging
    from app.updates import UpdateCheckError, check_for_update

    log = setup_logging()
    try:
        info = check_for_update()
    except UpdateCheckError as exc:
        log.error("UPDATE SELFTEST FAILED: %s", exc)
        return True
    log.info(
        "UPDATE SELFTEST OK current=%s latest=%s newer=%s asset=%s",
        info.current,
        info.latest,
        info.is_newer,
        info.asset_url,
    )
    return True


def main() -> int:
    _prepare_ascii_ca_bundle()
    if _check_link(sys.argv):
        return 0
    if _check_download(sys.argv):
        return 0
    if _check_update(sys.argv):
        return 0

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
