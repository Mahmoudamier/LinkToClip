"""Simple, organised Arabic settings page with descriptive rows."""

from __future__ import annotations

import threading
from pathlib import Path

from PySide6.QtCore import QObject, QSignalBlocker, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..constants import (
    APP_DISPLAY_NAME,
    APP_GITHUB,
    APP_PLATFORM,
    APP_PLATFORM_DETAIL,
    APP_TOOL_NAME,
    APP_VERSION,
)
from ..updates import UpdateInfo, check_for_update
from .icons import icon, logo_pixmap


class _UpdateWorker(QObject):
    """Runs the GitHub request away from the GUI thread."""

    finished = Signal(object)
    failed = Signal(str)

    def run(self) -> None:
        try:
            info = check_for_update(APP_VERSION)
        except Exception as exc:  # noqa: BLE001 - shown as an Arabic message
            try:
                self.failed.emit(str(exc))
            except RuntimeError:  # window was closed while the check was running
                pass
            return
        try:
            self.finished.emit(info)
        except RuntimeError:  # window was closed while the check was running
            pass


class SettingsView(QWidget):
    setting_changed = Signal(str, object)
    clear_history_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Root")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self._update_thread: threading.Thread | None = None
        self._update_worker: _UpdateWorker | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll)

        container = QWidget()
        container.setMaximumWidth(860)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(36, 28, 36, 30)
        layout.setSpacing(14)
        scroll.setWidget(container)

        heading = QLabel("الإعدادات")
        heading.setObjectName("Heading")
        layout.addWidget(heading)
        subtitle = QLabel("خصص البرنامج بالطريقة التي تناسبك — تُحفظ التغييرات تلقائيًا.")
        subtitle.setObjectName("HeadingMuted")
        layout.addWidget(subtitle)

        # ---------- downloads ----------
        section, body = self._section("التنزيلات", "folder", "أين ومتى يتم حفظ ملفاتك")
        folder_control = QWidget()
        folder_control.setMinimumWidth(0)
        folder_layout = QHBoxLayout(folder_control)
        folder_layout.setContentsMargins(0, 0, 0, 0)
        folder_layout.setSpacing(8)
        self.folder_edit = QLineEdit()
        self.folder_edit.setReadOnly(True)
        self.folder_edit.setMinimumWidth(180)
        self.folder_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        browse = QPushButton("اختيار مجلد…")
        browse.setIcon(icon("folder"))
        browse.clicked.connect(self._browse)
        folder_layout.addWidget(self.folder_edit, 1)
        folder_layout.addWidget(browse)
        body.addWidget(self._row("مجلد التنزيلات", "سيُحفظ كل ملف جديد في هذا المجلد.", folder_control))

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["فيديو", "صوت"])
        self.mode_combo.currentIndexChanged.connect(
            lambda i: self.setting_changed.emit(
                "default_mode", "video" if i == 0 else "audio"
            )
        )
        body.addWidget(self._row("الصيغة الافتراضية", "اختر ما يظهر محددًا عند تحليل رابط جديد.", self.mode_combo))

        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["الأفضل المتاح", "الأقل المتاح"])
        self.quality_combo.currentIndexChanged.connect(
            lambda i: self.setting_changed.emit(
                "default_quality", "best" if i == 0 else "lowest"
            )
        )
        body.addWidget(self._row("الجودة الافتراضية", "يمكنك تغيير الجودة لكل رابط قبل التحميل.", self.quality_combo))

        self.concurrent_spin = QSpinBox()
        self.concurrent_spin.setRange(1, 5)
        self.concurrent_spin.setSuffix(" تنزيلات")
        self.concurrent_spin.valueChanged.connect(
            lambda v: self.setting_changed.emit("max_concurrent", v)
        )
        body.addWidget(self._row("عدد التنزيلات المتزامنة", "من 1 إلى 5 تنزيلات في نفس الوقت.", self.concurrent_spin))
        layout.addWidget(section)

        # ---------- appearance ----------
        section, body = self._section("المظهر", "settings", "اجعل البرنامج مريحًا لعينك")
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["حسب النظام", "فاتح", "داكن"])
        self.theme_combo.currentIndexChanged.connect(
            lambda i: self.setting_changed.emit(
                "theme", ("system", "light", "dark")[i]
            )
        )
        body.addWidget(self._row("شكل البرنامج", "يتغير المظهر فور اختيارك له.", self.theme_combo))
        layout.addWidget(section)

        # ---------- about ----------
        section, body = self._section("معلومات البرنامج", "info", "الإصدار والتراخيص")
        about_head = QHBoxLayout()
        about_head.setSpacing(14)
        logo = QLabel()
        logo.setPixmap(logo_pixmap(54, 54))
        logo.setFixedSize(54, 54)
        about_head.addWidget(logo, 0, Qt.AlignmentFlag.AlignTop)
        about_text = QVBoxLayout()
        about_text.setSpacing(3)
        name = QLabel(f"{APP_DISPLAY_NAME} ({APP_PLATFORM})")
        name.setObjectName("Title")
        about_text.addWidget(name)
        version = QLabel(f"الإصدار {APP_VERSION}  •  {APP_PLATFORM_DETAIL}")
        version.setObjectName("Muted")
        about_text.addWidget(version)
        license_label = QLabel(
            "مبني باستخدام PySide6 و yt-dlp و FFmpeg. تراخيص الأطراف الثالثة مرفقة داخل الحزمة المحمولة."
        )
        license_label.setObjectName("Hint")
        license_label.setWordWrap(True)
        about_text.addWidget(license_label)
        link = QLabel(f'<a href="{APP_GITHUB}">المصدر والوثائق على GitHub</a>')
        link.setObjectName("QuietLink")
        link.setOpenExternalLinks(True)
        about_text.addWidget(link)
        about_head.addLayout(about_text, 1)
        body.addLayout(about_head)

        update_row = QHBoxLayout()
        update_row.setSpacing(12)
        self.update_button = QPushButton("التحقق من التحديثات")
        self.update_button.setIcon(icon("refresh"))
        self.update_button.setToolTip("سيتحقق البرنامج من وجود إصدار أحدث على GitHub")
        self.update_button.clicked.connect(self._check_updates)
        update_row.addWidget(self.update_button, 0)
        self.update_status = QLabel(f"أنت تستخدم الإصدار {APP_VERSION}.")
        self.update_status.setObjectName("Muted")
        self.update_status.setWordWrap(True)
        update_row.addWidget(self.update_status, 1)
        body.addLayout(update_row)
        self.ffmpeg_label = QLabel("")
        self.ffmpeg_label.setObjectName("StatusPill")
        self.ffmpeg_label.setWordWrap(True)
        body.addWidget(self.ffmpeg_label)
        layout.addWidget(section)

        # ---------- destructive action ----------
        section, body = self._section("مسح السجل", "trash", "إدارة بيانات التنزيلات")
        hint = QLabel(
            "سيتم حذف كل العناصر من قائمة التنزيلات. لن يتم حذف الملفات من جهازك."
        )
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        body.addWidget(hint)
        clear_row = QHBoxLayout()
        clear = QPushButton("مسح سجل التنزيلات")
        clear.setObjectName("Danger")
        clear.setIcon(icon("trash", "#B4474F"))
        clear.clicked.connect(self._confirm_clear)
        clear_row.addWidget(clear)
        clear_row.addStretch(1)
        body.addLayout(clear_row)
        layout.addWidget(section)

        layout.addStretch(1)

    def _section(self, title: str, icon_name: str, description: str) -> tuple[QFrame, QVBoxLayout]:
        section = QFrame()
        section.setObjectName("SettingsSection")
        section_layout = QVBoxLayout(section)
        section_layout.setContentsMargins(18, 15, 18, 15)
        section_layout.setSpacing(11)
        head = QHBoxLayout()
        head.setSpacing(10)
        glyph = QLabel()
        glyph.setPixmap(icon(icon_name).pixmap(20, 20))
        glyph.setFixedSize(20, 20)
        head.addWidget(glyph, 0, Qt.AlignmentFlag.AlignTop)
        texts = QVBoxLayout()
        texts.setSpacing(2)
        label = QLabel(title)
        label.setObjectName("SubHeading")
        texts.addWidget(label)
        sub = QLabel(description)
        sub.setObjectName("Hint")
        texts.addWidget(sub)
        head.addLayout(texts, 1)
        section_layout.addLayout(head)
        separator = QFrame()
        separator.setObjectName("Separator")
        section_layout.addWidget(separator)
        return section, section_layout

    def _row(self, title: str, description: str, control: QWidget) -> QFrame:
        row = QFrame()
        row.setObjectName("SettingRow")
        row.setMinimumWidth(0)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(16)
        text = QVBoxLayout()
        text.setSpacing(2)
        label = QLabel(title)
        label.setObjectName("Title")
        label.setMinimumWidth(0)
        text.addWidget(label)
        hint = QLabel(description)
        hint.setObjectName("Hint")
        hint.setWordWrap(True)
        hint.setMinimumWidth(0)
        text.addWidget(hint)
        layout.addLayout(text, 1)
        control.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        if isinstance(control, QComboBox):
            control.setMinimumWidth(190)
        layout.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
        return row

    def load(self, settings) -> None:
        blockers = [
            QSignalBlocker(self.mode_combo),
            QSignalBlocker(self.quality_combo),
            QSignalBlocker(self.theme_combo),
            QSignalBlocker(self.concurrent_spin),
        ]
        self.folder_edit.setText(settings.download_dir)
        self.mode_combo.setCurrentIndex(0 if settings.default_mode == "video" else 1)
        self.quality_combo.setCurrentIndex(
            0 if settings.default_quality == "best" else 1
        )
        self.theme_combo.setCurrentIndex(("system", "light", "dark").index(settings.theme))
        self.concurrent_spin.setValue(settings.max_concurrent)
        blockers.clear()

    def set_ffmpeg_status(self, available: bool) -> None:
        self.ffmpeg_label.setText(
            "FFmpeg: مدمج وجاهز للعمل."
            if available
            else (
                "FFmpeg: غير موجود. بعض الصيغ مخفية حتى يتم وضع "
                f"{APP_TOOL_NAME} داخل مجلد tools."
            )
        )

    # ---- updates ----
    def _check_updates(self) -> None:
        if self._update_thread is not None and self._update_thread.is_alive():
            return
        self.update_button.setEnabled(False)
        self.update_button.setText("جارٍ التحقق…")
        self.update_status.setText("جارٍ الاتصال بجيت هب للتحقق من آخر إصدار…")
        worker = _UpdateWorker(self)
        worker.finished.connect(self._on_update_checked)
        worker.failed.connect(self._on_update_failed)
        self._update_worker = worker
        self._update_thread = threading.Thread(
            target=worker.run, name="linktoclip-update-check", daemon=True
        )
        self._update_thread.start()

    def _reset_update_button(self) -> None:
        self.update_button.setEnabled(True)
        self.update_button.setText("التحقق من التحديثات")

    def _on_update_checked(self, info: UpdateInfo) -> None:
        self._reset_update_button()
        if not info.is_newer:
            self.update_status.setText(f"أنت تستخدم أحدث إصدار ({APP_VERSION}).")
            box = QMessageBox(self)
            box.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            box.setWindowTitle("لا يوجد تحديث")
            box.setIcon(QMessageBox.Icon.Information)
            box.setText(f"أنت تستخدم أحدث إصدار من {APP_DISPLAY_NAME} ({APP_PLATFORM}).")
            box.setInformativeText(f"الإصدار الحالي: {APP_VERSION}")
            box.addButton("حسنًا", QMessageBox.ButtonRole.AcceptRole)
            box.exec()
            return

        self.update_status.setText(f"يتوفر إصدار أحدث: {info.latest}")
        box = QMessageBox(self)
        box.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        box.setWindowTitle("تحديث متاح")
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(f"يوجد إصدار أحدث من {APP_DISPLAY_NAME} ({APP_PLATFORM}).")
        box.setInformativeText(
            f"الإصدار الحالي: {APP_VERSION}\n"
            f"أحدث إصدار: {info.latest}\n\n"
            "افتح صفحة التنزيل لتحميل النسخة الجديدة؟"
        )
        download = box.addButton("تنزيل التحديث", QMessageBox.ButtonRole.YesRole)
        later = box.addButton("لاحقًا", QMessageBox.ButtonRole.NoRole)
        box.setDefaultButton(download)
        box.exec()
        if box.clickedButton() is download:
            QDesktopServices.openUrl(QUrl(info.asset_url or info.html_url))

    def _on_update_failed(self, message: str) -> None:
        self._reset_update_button()
        self.update_status.setText(message)
        box = QMessageBox(self)
        box.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        box.setWindowTitle("تعذّر التحقق من التحديثات")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setText(message or "تعذّر التحقق من التحديثات الآن. حاول مرة أخرى.")
        box.addButton("حسنًا", QMessageBox.ButtonRole.AcceptRole)
        box.exec()

    def _browse(self) -> None:
        current = self.folder_edit.text()
        path = QFileDialog.getExistingDirectory(self, "اختر مجلد التنزيلات", current)
        if path:
            self.folder_edit.setText(path)
            self.setting_changed.emit("download_dir", str(Path(path)))

    def _confirm_clear(self) -> None:
        box = QMessageBox(self)
        box.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        box.setWindowTitle("مسح سجل التنزيلات؟")
        box.setText("سيتم حذف جميع العناصر من قائمة التنزيلات. الملفات نفسها لن تُحذف.")
        box.setIcon(QMessageBox.Icon.Question)
        yes = box.addButton("نعم، مسح السجل", QMessageBox.ButtonRole.YesRole)
        no = box.addButton("إلغاء", QMessageBox.ButtonRole.NoRole)
        box.setDefaultButton(no)
        box.exec()
        if box.clickedButton() is yes:
            self.clear_history_requested.emit()
