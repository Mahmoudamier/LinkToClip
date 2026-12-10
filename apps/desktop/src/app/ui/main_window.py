"""Main window: wires Arabic RTL views, services and stores together."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QTimer, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..constants import APP_DISPLAY_NAME, APP_PLATFORM, APP_VERSION
from ..core.downloader import DownloadManager
from ..core.extractor import AnalysisService
from ..detection import friendly_url_error
from ..extraction.registry import detect_provider
from ..history import HistoryStore
from ..logging_setup import get_logger
from ..paths import ffmpeg_available
from ..settings import SettingsStore
from .downloads_view import DownloadsView
from .home_view import HomeView
from .icons import app_window_icon, logo_pixmap
from .settings_view import SettingsView
from .theme import apply_theme

log = get_logger("ui")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setWindowTitle(f"{APP_DISPLAY_NAME} ({APP_PLATFORM}) {APP_VERSION}")
        self.setWindowIcon(app_window_icon())
        self.resize(1020, 760)
        self.setMinimumSize(820, 600)

        self.settings = SettingsStore()
        self.history = HistoryStore()
        self.manager = DownloadManager(self.settings, self.history, self)
        self.analysis = AnalysisService(self)
        self._last_status = "جاهز"

        root = QWidget()
        root.setObjectName("Root")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.setCentralWidget(root)

        root_layout.addLayout(self._build_top_bar())

        self.pages = QStackedWidget()
        self.home = HomeView()
        self.downloads = DownloadsView()
        self.settings_view = SettingsView()
        for view in (self.home, self.downloads, self.settings_view):
            view.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.pages.addWidget(self.home)
        self.pages.addWidget(self.downloads)
        self.pages.addWidget(self.settings_view)
        root_layout.addWidget(self.pages, 1)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_label = QLabel("جاهز")
        self.status_bar.addWidget(self.status_label, 1)
        self.downloads_status = QToolButton()
        self.downloads_status.setText("التنزيلات")
        self.downloads_status.setObjectName("Nav")
        self.downloads_status.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.downloads_status.clicked.connect(lambda: self._navigate(1))
        self.status_bar.addPermanentWidget(self.downloads_status)
        version_label = QLabel(f"الإصدار {APP_VERSION} · {APP_PLATFORM}")
        self.status_bar.addPermanentWidget(version_label)

        self._connect_signals()
        apply_theme(self.settings.value.theme, self)
        self.settings_view.load(self.settings.value)
        self.settings_view.set_ffmpeg_status(ffmpeg_available())
        self.downloads.reload(self.history.records)
        self._update_downloads_status()
        self._navigate(0)
        QTimer.singleShot(150, self._check_clipboard)

    def _build_top_bar(self) -> QHBoxLayout:
        bar = QHBoxLayout()
        bar.setObjectName("TopBar")
        bar.setContentsMargins(22, 12, 22, 12)
        bar.setSpacing(14)

        logo = QLabel()
        logo.setPixmap(logo_pixmap(36, 36))
        logo.setFixedSize(36, 36)
        bar.addWidget(logo)

        brand_col = QVBoxLayout()
        brand_col.setSpacing(0)
        brand = QLabel(APP_DISPLAY_NAME)
        brand.setObjectName("Brand")
        brand_col.addWidget(brand)
        hint = QLabel(f"{APP_PLATFORM} · الصق · اختر · حمّل")
        hint.setObjectName("BrandHint")
        brand_col.addWidget(hint)
        bar.addLayout(brand_col)
        bar.addSpacing(10)

        # Always visible: start another download from any page or state.
        self.new_download_button = QPushButton("تنزيل جديد")
        self.new_download_button.setObjectName("NewDownload")
        self.new_download_button.setToolTip("بدء تنزيل رابط جديد في أي وقت")
        self.new_download_button.setMinimumHeight(36)
        self.new_download_button.clicked.connect(self._start_new_download)
        bar.addWidget(self.new_download_button)
        bar.addSpacing(8)

        nav = QHBoxLayout()
        nav.setSpacing(3)
        self.nav_buttons = []
        for index, text in enumerate(("الرئيسية", "التنزيلات", "الإعدادات")):
            button = QToolButton()
            button.setText(text)
            button.setObjectName("Nav")
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            button.clicked.connect(lambda checked=False, i=index: self._navigate(i))
            nav.addWidget(button)
            self.nav_buttons.append(button)
        bar.addLayout(nav)
        bar.addStretch(1)
        return bar

    def _connect_signals(self) -> None:
        self.home.url_edit.textChanged.connect(self._on_url_changed)
        self.home.paste_requested.connect(self._paste_from_clipboard)
        self.home.analyze_requested.connect(self._analyze)
        self.home.download_requested.connect(self._start_download)
        self.home.cancel_record.connect(self.manager.cancel)
        self.home.pause_record.connect(self.manager.toggle_pause)
        self.home.open_file.connect(self.open_file)
        self.home.open_folder.connect(self.open_folder)
        self.home.retry_record.connect(self.manager.retry)

        self.analysis.result.connect(self._on_analysis_result)
        self.analysis.failed.connect(lambda msg: self.home.show_error(msg))

        self.manager.record_added.connect(self.downloads.add_record)
        self.manager.record_updated.connect(self._on_record_updated)
        self.manager.record_removed.connect(self.downloads.remove_record)
        self.manager.queue_changed.connect(self._update_downloads_status)

        self.downloads.open_file.connect(self.open_file)
        self.downloads.open_folder.connect(self.open_folder)
        self.downloads.cancel.connect(self.manager.cancel)
        self.downloads.pause.connect(self.manager.toggle_pause)
        self.downloads.retry.connect(self.manager.retry)
        self.downloads.remove.connect(self.manager.remove)
        self.downloads.go_home_requested.connect(lambda: self._navigate(0))
        self.downloads.new_download_requested.connect(self._start_new_download)

        self.settings_view.setting_changed.connect(self._on_setting_changed)
        self.settings_view.clear_history_requested.connect(self.manager.clear_history)

    # ---- navigation / status ----
    def _navigate(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        for position, button in enumerate(self.nav_buttons):
            button.setObjectName("NavActive" if position == index else "Nav")
            button.style().polish(button)

    def _start_new_download(self) -> None:
        """Reset the home form and focus the URL field for another download."""
        self.home._start_new_link()
        self._navigate(0)

    def _set_status(self, text: str) -> None:
        self._last_status = text
        self.status_label.setText(text)

    def _update_downloads_status(self) -> None:
        active = self.manager.active_count + self.manager.pending_count
        self.downloads_status.setText(
            f"التنزيلات ({active})" if active else "التنزيلات"
        )

    # ---- home flow ----
    def _on_url_changed(self, text: str) -> None:
        self.home.set_detected(detect_provider(text))
        self.home.clipboard_hint.hide()
        if not text.strip():
            self.home.error_label.hide()

    def _check_clipboard(self) -> None:
        try:
            text = QApplication.clipboard().text()
        except Exception:  # noqa: BLE001 - clipboard can be locked by other apps
            return
        provider = detect_provider(text)
        if provider:
            self.home.set_clipboard_hint(provider)

    def _paste_from_clipboard(self) -> None:
        try:
            text = QApplication.clipboard().text().strip()
        except Exception:  # noqa: BLE001
            return
        if text:
            self.home.url_edit.setText(text)
            self.home.clipboard_hint.hide()

    def _analyze(self, url: str) -> None:
        provider = detect_provider(url)
        if not provider:
            self.home.show_error(friendly_url_error(url))
            return
        self.home.show_analysis_started()
        self._set_status(f"جارٍ تحليل رابط {provider.display_name}…")
        self.analysis.analyze(url)

    def _on_analysis_result(self, info) -> None:
        self.home.show_media(
            info, self.settings.value.default_mode, self.settings.value.default_quality
        )
        self._set_status(f"جاهز للتحميل · {info.title[:60]}")

    def _start_download(self, request) -> None:
        record = self.manager.enqueue(request)
        self.home.set_active_record(record.id)
        self._set_status("تم بدء التحميل")
        self._navigate(0)

    def _on_record_updated(self, record) -> None:
        self.downloads.update_record(record)
        self.home.update_record(record)
        if record.status == "completed":
            self._set_status("اكتمل التحميل")
        elif record.status == "failed":
            self._set_status("فشل التحميل — راجع صفحة التنزيلات للتفاصيل")
        elif record.status == "downloading" and record.progress > 0:
            self._set_status(f"جارٍ التحميل… {int(record.progress * 100)}%")

    # ---- file actions ----
    def open_file(self, path: str) -> None:
        if path and Path(path).is_file():
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))
        else:
            self._set_status("الملف لم يعد موجودًا")

    def open_folder(self, path: str) -> None:
        if not path:
            return
        folder = Path(path)
        target = folder.parent if folder.is_file() else folder
        if target.is_dir():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))
        else:
            self._set_status("المجلد لم يعد موجودًا")

    # ---- settings ----
    def _on_setting_changed(self, key: str, value) -> None:
        self.settings.save(**{key: value})
        if key == "theme":
            apply_theme(value, self)
        elif key == "max_concurrent":
            self.manager.set_max_concurrent(value)
        self._set_status("تم حفظ الإعدادات")

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt convention
        if self.manager.active_count:
            box = QMessageBox(self)
            box.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            box.setWindowTitle("تنزيلات قيد التنفيذ")
            box.setText(
                "ما زالت هناك تنزيلات قيد التنفيذ. هل تريد الإغلاق على أي حال؟ يمكنك إعادة المحاولة لاحقًا."
            )
            box.setIcon(QMessageBox.Icon.Question)
            quit_button = box.addButton("نعم، إغلاق", QMessageBox.ButtonRole.YesRole)
            stay_button = box.addButton("البقاء في البرنامج", QMessageBox.ButtonRole.NoRole)
            box.setDefaultButton(stay_button)
            box.exec()
            if box.clickedButton() is stay_button:
                event.ignore()
                return
        event.accept()
