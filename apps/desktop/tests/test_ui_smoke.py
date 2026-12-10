"""UI smoke test: constructs the full window offscreen and drives the flow."""

import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from app.constants import MEDIA_VIDEO  # noqa: E402
from app.models import (  # noqa: E402
    DownloadRecord,
    MediaInfo,
    PlaylistInfo,
    PlaylistItem,
    QualityOption,
)
from app.ui.main_window import MainWindow  # noqa: E402


class UiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_window_constructs_and_detects(self):
        window = MainWindow()
        window.home.url_edit.setText("https://youtu.be/abc123")
        self.assertIn("YouTube", window.home.platform_badge.text())
        window.home.url_edit.setText("https://soundcloud.com/artist/track")
        self.assertIn("SoundCloud", window.home.platform_badge.text())
        window.close()

    def test_media_preview_and_quality_selection(self):
        window = MainWindow()
        option = QualityOption(
            key="720", label="720p HD", detail="MP4", selector="22",
            generic_selector="b[height=720]/fail", is_best=True, ext="mp4",
        )
        audio = QualityOption(
            key="128", label="128 kbps", detail="M4A", selector="140",
            generic_selector="ba[abr=128]/fail", is_best=True, ext="m4a",
        )
        info = MediaInfo(
            url="https://www.youtube.com/watch?v=abc", platform="youtube", title="Test clip",
            thumbnail=None, duration=120, media_kind=MEDIA_VIDEO,
            video_options=[option], audio_options=[audio],
        )
        window.home.show_media(info, "video", "best")
        self.assertFalse(window.home.options_panel.isHidden())
        self.assertFalse(window.home.video_button.isHidden())
        self.assertEqual(window.home._quality_rows[0].option.label, "720p HD")
        self.assertTrue(window.home.download_button.isEnabled())
        window.home._set_mode("audio")
        self.assertEqual(window.home._quality_rows[0].option.label, "128 kbps")
        window.close()

    def test_playlist_selection(self):
        window = MainWindow()
        items = [PlaylistItem(index=1, id="a", title="One", url="https://youtu.be/a")]
        playlist = PlaylistInfo(title="My List", url="https://youtube.com/playlist?list=PL1", thumbnail=None, items=items, platform="youtube")
        option = QualityOption(key="720", label="720p HD", detail="MP4", selector="22", is_best=True)
        info = MediaInfo(
            url=playlist.url, platform="youtube", title="My List", thumbnail=None, duration=None,
            media_kind="playlist", video_options=[option], audio_options=[], playlist=playlist,
        )
        window.home.show_media(info, "video", "best")
        self.assertIn("عنصر واحد", window.home.download_button.text())
        window.home._set_all_items(False)
        self.assertIn("اختر عناصر قائمة التشغيل", window.home.download_button.text())
        window.close()

    def test_arabic_rtl_shell_and_long_titles(self):
        window = MainWindow()
        self.assertEqual(window.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        self.assertEqual(window.home.layoutDirection(), Qt.LayoutDirection.RightToLeft)
        self.assertEqual(
            window.downloads.layoutDirection(), Qt.LayoutDirection.RightToLeft
        )
        self.assertEqual(
            [button.text() for button in window.nav_buttons],
            ["الرئيسية", "التنزيلات", "الإعدادات"],
        )
        self.assertEqual(window.status_label.text(), "جاهز")

        long_title = "عنوان طويل جدًا " * 20
        record = DownloadRecord(
            id="long-title",
            title=long_title,
            url="https://youtu.be/abc123",
            platform="youtube",
            mode="video",
            quality_label="720p HD",
        )
        window.downloads.add_record(record)
        row = window.downloads._rows["long-title"]
        self.assertTrue(row.title.wordWrap())
        self.assertEqual(row.title.text(), long_title)
        window.close()

    def test_second_link_flow_without_restart(self):
        window = MainWindow()
        option = QualityOption(
            key="720", label="720p HD", detail="MP4", selector="22",
            is_best=True, ext="mp4",
        )
        info = MediaInfo(
            url="https://www.youtube.com/watch?v=abc", platform="youtube",
            title="First clip", thumbnail=None, duration=60,
            media_kind=MEDIA_VIDEO, video_options=[option], audio_options=[],
        )
        window.home.show_media(info, "video", "best")
        self.assertFalse(window.home.new_link_button.isHidden())
        window.home.set_active_record("record-1")
        self.assertFalse(window.home.new_link_button.isHidden())
        window.home.url_edit.setText("https://youtu.be/second")
        window.home.new_link_button.click()
        self.assertFalse(window.home.input_widget.isHidden())
        self.assertTrue(window.home.new_link_button.isHidden())
        self.assertEqual(window.home.url_edit.text(), "")
        window.close()

    def test_downloads_filters_and_visible_actions(self):
        window = MainWindow()
        record = DownloadRecord(
            id="completed-1", title="Done clip", url="https://youtu.be/a",
            platform="youtube", mode="video", quality_label="720p HD",
            status="completed", output_path="C:/fake/clip.mp4",
        )
        window.downloads.add_record(record)
        row = window.downloads._rows["completed-1"]
        self.assertFalse(row.open_button.isHidden())
        self.assertTrue(row.pause_button.isHidden())
        window.downloads._set_filter("active")
        self.assertTrue(row.isHidden())
        window.downloads._set_filter("done")
        self.assertFalse(row.isHidden())
        window.close()

    def test_transparent_logo_assets(self):
        assets = os.path.join(os.path.dirname(__file__), "..", "assets")
        for name in ("logo_source.png", "logo.png", "logo_transparent.png", "app.ico"):
            self.assertTrue(os.path.isfile(os.path.join(assets, name)), name)
        from PySide6.QtGui import QImage
        from app.ui.icons import logo_pixmap

        image = QImage(os.path.join(assets, "logo.png"))
        self.assertFalse(image.isNull())
        self.assertTrue(image.hasAlphaChannel())
        self.assertEqual(image.pixelColor(0, 0).alpha(), 0)
        self.assertFalse(logo_pixmap(48, 48).isNull())

    def test_calm_palette_applied(self):
        from app.ui import theme

        self.assertNotEqual(theme.BRAND["cyan"], "#20C9E8")
        self.assertEqual(theme.LIGHT["accent"], "#0E7490")
        self.assertEqual(theme.DARK["accent"], theme.BRAND["cyan"])


    def test_persistent_new_download_button(self):
        window = MainWindow()
        button = window.new_download_button
        self.assertEqual(button.text(), "تنزيل جديد")
        self.assertFalse(button.isHidden())
        for index in range(3):
            window._navigate(index)
            self.assertFalse(button.isHidden())

        window.home.url_edit.setText("https://youtu.be/old")
        window._navigate(2)
        button.click()
        self.assertEqual(window.pages.currentIndex(), 0)
        self.assertEqual(window.home.url_edit.text(), "")
        window.close()

    def test_bundled_tajawal_font(self):
        from PySide6.QtGui import QFontDatabase

        from app.ui import theme

        assets = os.path.join(os.path.dirname(__file__), "..", "assets", "fonts")
        for name in theme.BUNDLED_FONT_FILES:
            self.assertTrue(os.path.isfile(os.path.join(assets, name)), name)

        families = theme.arabic_font_families()
        self.assertEqual(families[0], "Tajawal")
        self.assertIn("Tajawal", QFontDatabase.families())
        self.assertIn('"Tajawal"', theme.build_stylesheet("light"))


    def test_window_icon_uses_bundled_ico(self):
        from app.constants import APP_VERSION
        from app.ui.icons import app_window_icon

        self.assertRegex(APP_VERSION, r"^\d+\.\d+\.\d+$")
        self.assertFalse(app_window_icon().isNull())

    def test_update_check_control_present(self):
        from app.constants import APP_PLATFORM, APP_VERSION

        window = MainWindow()
        self.assertEqual(
            window.settings_view.update_button.text(), "التحقق من التحديثات"
        )
        self.assertIn(APP_VERSION, window.settings_view.update_status.text())
        self.assertIn(APP_PLATFORM, window.windowTitle())
        window.close()


if __name__ == "__main__":
    unittest.main()
