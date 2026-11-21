"""Downloads page: comfortable Arabic cards with clear status and actions."""

from __future__ import annotations

import os

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..constants import (
    STATUS_CANCELLED,
    STATUS_COMPLETED,
    STATUS_DOWNLOADING,
    STATUS_FAILED,
    STATUS_PAUSED,
    STATUS_QUEUED,
)
from ..core.format_logic import human_duration, human_size
from ..models import Platform
from .icons import icon, platform_badge_icon
from .text import ar_count, ar_mode, ar_quality_text, ar_status
from .widgets import ThumbnailView

_ACTIVE = (STATUS_QUEUED, STATUS_PAUSED, STATUS_DOWNLOADING)


def _set_layout_visible(layout, visible: bool) -> None:
    """Show/hide every widget in a layout (layouts themselves have no setVisible)."""
    for index in range(layout.count()):
        item = layout.itemAt(index)
        widget = item.widget()
        if widget is not None:
            widget.setVisible(visible)
        elif item.layout() is not None:
            _set_layout_visible(item.layout(), visible)


class DownloadRow(QFrame):
    open_file = Signal(str)
    open_folder = Signal(str)
    cancel = Signal(str)
    pause = Signal(str)
    retry = Signal(str)
    remove = Signal(str)

    def __init__(self, record, parent: QWidget | None = None):
        super().__init__(parent)
        self.record = record
        self.setObjectName("Card")
        self.setMinimumWidth(0)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        # ---- top: thumbnail + details ----
        top = QHBoxLayout()
        top.setSpacing(14)
        self.thumbnail = ThumbnailView(78, 52)
        self.thumbnail.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        top.addWidget(self.thumbnail, 0, Qt.AlignmentFlag.AlignTop)
        if record.thumbnail:
            self.thumbnail.set_url(record.thumbnail)

        middle = QVBoxLayout()
        middle.setSpacing(5)
        middle.setContentsMargins(0, 0, 0, 0)

        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        self.title = QLabel(record.title)
        self.title.setObjectName("Title")
        self.title.setWordWrap(True)
        self.title.setMinimumWidth(0)
        self.title.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        title_row.addWidget(self.title, 1)
        self.platform_badge = QLabel()
        self.platform_badge.setPixmap(
            platform_badge_icon(record.platform, 18).pixmap(18, 18)
        )
        title_row.addWidget(self.platform_badge, 0, Qt.AlignmentFlag.AlignTop)
        self.status_label = QLabel("")
        self.status_label.setObjectName("StatusPill")
        self.status_label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        title_row.addWidget(self.status_label, 0, Qt.AlignmentFlag.AlignTop)
        middle.addLayout(title_row)

        self.meta = QLabel("")
        self.meta.setObjectName("Muted")
        self.meta.setWordWrap(True)
        self.meta.setMinimumWidth(0)
        middle.addWidget(self.meta)

        self.progress_row = QHBoxLayout()
        self.progress_row.setSpacing(9)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setFixedHeight(7)
        self.bar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.progress_row.addWidget(self.bar, 1)
        self.percent = QLabel("")
        self.percent.setObjectName("Muted")
        self.percent.setFixedWidth(42)
        self.progress_row.addWidget(self.percent)
        middle.addLayout(self.progress_row)

        self.details = QHBoxLayout()
        self.details.setSpacing(12)
        self.speed_label = QLabel("")
        self.speed_label.setObjectName("Hint")
        self.eta_label = QLabel("")
        self.eta_label.setObjectName("Hint")
        for label in (self.speed_label, self.eta_label):
            label.setMinimumWidth(0)
            label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            self.details.addWidget(label)
        middle.addLayout(self.details)
        top.addLayout(middle, 1)
        layout.addLayout(top)

        # ---- bottom: explicit, easy-to-reach actions ----
        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.open_button = QPushButton("فتح الملف")
        self.open_button.setIcon(icon("open"))
        self.open_button.setToolTip("فتح الملف الذي تم تنزيله")
        self.open_button.clicked.connect(lambda: self.open_file.emit(self.record.output_path))
        self.folder_button = QPushButton("فتح المجلد")
        self.folder_button.setIcon(icon("folder"))
        self.folder_button.setToolTip("فتح المجلد الذي يحتوي الملف")
        self.folder_button.clicked.connect(lambda: self.open_folder.emit(self.record.output_path))

        self.pause_button = QPushButton("إيقاف مؤقت")
        self.pause_button.setIcon(icon("pause"))
        self.pause_button.setToolTip("إيقاف مؤقت أو متابعة التحميل")
        self.pause_button.clicked.connect(lambda: self.pause.emit(self.record.id))
        self.cancel_button = QPushButton("إلغاء")
        self.cancel_button.setIcon(icon("close"))
        self.cancel_button.setToolTip("إلغاء التحميل الحالي")
        self.cancel_button.clicked.connect(lambda: self.cancel.emit(self.record.id))
        self.retry_button = QPushButton("إعادة المحاولة")
        self.retry_button.setIcon(icon("refresh"))
        self.retry_button.setToolTip("إعادة محاولة التحميل")
        self.retry_button.clicked.connect(lambda: self.retry.emit(self.record.id))
        self.remove_button = QToolButton()
        self.remove_button.setObjectName("IconAction")
        self.remove_button.setIcon(icon("trash"))
        self.remove_button.setToolTip("حذف من السجل")
        self.remove_button.clicked.connect(lambda: self.remove.emit(self.record.id))

        self.more_button = QToolButton()
        self.more_button.setObjectName("IconAction")
        self.more_button.setIcon(icon("more"))
        self.more_button.setToolTip("خيارات إضافية")
        self.menu = QMenu(self)
        self.pause_action = self.menu.addAction("إيقاف مؤقت")
        self.pause_action.triggered.connect(lambda: self.pause.emit(self.record.id))
        self.resume_action = self.menu.addAction("متابعة")
        self.resume_action.triggered.connect(lambda: self.pause.emit(self.record.id))
        self.retry_action = self.menu.addAction("إعادة المحاولة")
        self.retry_action.triggered.connect(lambda: self.retry.emit(self.record.id))
        self.cancel_action = self.menu.addAction("إلغاء التحميل")
        self.cancel_action.triggered.connect(lambda: self.cancel.emit(self.record.id))
        self.remove_action = self.menu.addAction("حذف من السجل")
        self.remove_action.triggered.connect(lambda: self.remove.emit(self.record.id))
        self.more_button.setMenu(self.menu)
        self.more_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

        for button in (
            self.open_button,
            self.folder_button,
            self.pause_button,
            self.cancel_button,
            self.retry_button,
            self.remove_button,
        ):
            actions.addWidget(button)
        actions.addStretch(1)
        actions.addWidget(self.more_button)
        layout.addLayout(actions)
        self.update_record(record)

    def update_record(self, record) -> None:
        self.record = record
        self.title.setText(record.title)
        platform = Platform.DISPLAY.get(record.platform, record.platform)
        parts = [
            platform,
            ar_mode(record.mode),
            ar_quality_text(record.quality_label),
        ]
        if record.format_ext:
            parts.append(record.format_ext)
        if record.playlist_total:
            parts.append(f"{record.playlist_index or 0}/{record.playlist_total}")
        self.meta.setText("  •  ".join(parts))

        status = record.status
        self.status_label.setText(ar_status(record))
        self.status_label.setObjectName(
            "StatusActive" if status in _ACTIVE else (
                "StatusDone" if status == STATUS_COMPLETED else (
                    "StatusError" if status == STATUS_FAILED else "StatusPill"
                )
            )
        )
        self.status_label.style().polish(self.status_label)

        percent = int(max(0.0, min(1.0, record.progress)) * 100)
        self.bar.setValue(percent * 10)
        self.percent.setText(f"{percent}%")

        active = status in _ACTIVE
        finished = status == STATUS_COMPLETED

        if finished:
            size = human_size(self._output_size())
            if size:
                self.meta.setText(self.meta.text() + "  •  " + size)
            self.speed_label.setText("")
            self.eta_label.setText("")
        elif status == STATUS_FAILED:
            self.speed_label.setText(record.error or "فشل التحميل.")
            self.eta_label.setText("")
        elif status == STATUS_QUEUED:
            self.speed_label.setText("في الانتظار")
            self.eta_label.setText("")
        elif status in (STATUS_PAUSED, STATUS_CANCELLED):
            self.speed_label.setText("")
            self.eta_label.setText("")
        else:
            self.speed_label.setText(
                f"السرعة: {human_size(record.speed)}/ث" if record.speed else ""
            )
            self.eta_label.setText(
                f"المتبقي: {human_duration(record.eta)}" if record.eta else ""
            )

        _set_layout_visible(self.progress_row, active)
        _set_layout_visible(
            self.details,
            active or status in (STATUS_FAILED, STATUS_CANCELLED, STATUS_QUEUED),
        )
        self.open_button.setVisible(finished)
        self.folder_button.setVisible(finished)

        paused = status == STATUS_PAUSED
        self.pause_button.setVisible(status in (STATUS_DOWNLOADING, STATUS_PAUSED))
        self.pause_button.setText("متابعة" if paused else "إيقاف مؤقت")
        self.pause_button.setIcon(icon("play" if paused else "pause"))
        self.cancel_button.setVisible(active)
        self.retry_button.setVisible(status in (STATUS_FAILED, STATUS_CANCELLED))
        self.remove_button.setVisible(True)

        self.pause_action.setVisible(status in (STATUS_DOWNLOADING, STATUS_PAUSED))
        self.pause_action.setText("متابعة" if paused else "إيقاف مؤقت")
        self.resume_action.setVisible(False)
        self.retry_action.setVisible(status in (STATUS_FAILED, STATUS_CANCELLED))
        self.cancel_action.setVisible(active)

    def _output_size(self) -> int:
        try:
            return os.path.getsize(self.record.output_path) if self.record.output_path else 0
        except OSError:
            return 0


class DownloadsView(QWidget):
    open_file = Signal(str)
    new_download_requested = Signal()
    open_folder = Signal(str)
    cancel = Signal(str)
    pause = Signal(str)
    retry = Signal(str)
    remove = Signal(str)
    go_home_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Root")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self._rows: dict[str, DownloadRow] = {}
        self._filter = "all"

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll)

        container = QWidget()
        container.setMaximumWidth(940)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(36, 28, 36, 26)
        layout.setSpacing(14)
        scroll.setWidget(container)

        heading = QLabel("التنزيلات")
        heading.setObjectName("Heading")
        layout.addWidget(heading)
        subtitle = QLabel("تابع ملفاتك وأدر تحميلاتك من مكان واحد.")
        subtitle.setObjectName("HeadingMuted")
        layout.addWidget(subtitle)

        toolbar = QFrame()
        toolbar.setObjectName("Toolbar")
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(10, 8, 10, 8)
        toolbar_layout.setSpacing(6)
        self.count_label = QLabel("لا توجد تنزيلات حتى الآن")
        self.count_label.setObjectName("Muted")
        toolbar_layout.addWidget(self.count_label, 1)

        self.filter_buttons: dict[str, QToolButton] = {}
        for key, text in (("all", "الكل"), ("active", "نشط"), ("done", "منتهية")):
            button = QToolButton()
            button.setText(text)
            button.setObjectName("Filter")
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            button.clicked.connect(lambda checked=False, k=key: self._set_filter(k))
            toolbar_layout.addWidget(button)
            self.filter_buttons[key] = button
        new_link = QPushButton("تنزيل جديد")
        new_link.setIcon(icon("link"))
        new_link.setToolTip("بدء تنزيل رابط جديد")
        new_link.clicked.connect(self.new_download_requested.emit)
        toolbar_layout.addWidget(new_link)
        layout.addWidget(toolbar)
        self._set_filter("all")

        self.list_widget = QWidget()
        self.list_widget.setMinimumWidth(0)
        self.list_layout = QVBoxLayout(self.list_widget)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(10)
        self.list_layout.addStretch(1)
        layout.addWidget(self.list_widget, 1)

        self.empty = QFrame()
        self.empty.setObjectName("Card")
        empty_layout = QVBoxLayout(self.empty)
        empty_layout.setContentsMargins(28, 28, 28, 28)
        empty_layout.setSpacing(8)
        empty_title = QLabel("لا توجد تنزيلات حتى الآن")
        empty_title.setObjectName("SubHeading")
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_hint = QLabel("ستظهر الملفات التي تقوم بتنزيلها هنا.")
        empty_hint.setObjectName("Muted")
        empty_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        home_button = QPushButton("العودة للرئيسية")
        home_button.setObjectName("Quiet")
        home_button.clicked.connect(self.go_home_requested.emit)
        empty_layout.addStretch(1)
        empty_layout.addWidget(empty_title)
        empty_layout.addWidget(empty_hint)
        empty_layout.addSpacing(4)
        home_row = QHBoxLayout()
        home_row.addStretch(1)
        home_row.addWidget(home_button)
        home_row.addStretch(1)
        empty_layout.addLayout(home_row)
        empty_layout.addStretch(1)
        layout.addWidget(self.empty, 1)

    def reload(self, records: list) -> None:
        for record_id in list(self._rows):
            if record_id not in {r.id for r in records}:
                self.remove_record(record_id)
        for record in records:
            if record.id in self._rows:
                self._rows[record.id].update_record(record)
            else:
                self.add_record(record)
        self._update_count()

    def add_record(self, record) -> None:
        row = DownloadRow(record)
        row.open_file.connect(self.open_file.emit)
        row.open_folder.connect(self.open_folder.emit)
        row.cancel.connect(self.cancel.emit)
        row.pause.connect(self.pause.emit)
        row.retry.connect(self.retry.emit)
        row.remove.connect(self.remove.emit)
        self.list_layout.insertWidget(self.list_layout.count() - 1, row)
        self._rows[record.id] = row
        self._apply_filter(row)
        self._update_count()

    def update_record(self, record) -> None:
        row = self._rows.get(record.id)
        if row:
            row.update_record(record)
            self._apply_filter(row)
            self._update_count()

    def remove_record(self, record_id: str) -> None:
        rows = list(self._rows.values()) if record_id == "*" else [
            self._rows[record_id]
        ] if record_id in self._rows else []
        for row in rows:
            self._rows.pop(row.record.id, None)
            self.list_layout.removeWidget(row)
            row.deleteLater()
        self._update_count()

    def _set_filter(self, key: str) -> None:
        self._filter = key
        for name, button in self.filter_buttons.items():
            button.setObjectName("FilterActive" if name == key else "Filter")
            button.style().polish(button)
        for row in self._rows.values():
            self._apply_filter(row)

    def _apply_filter(self, row: DownloadRow) -> None:
        status = row.record.status
        if self._filter == "active":
            row.setVisible(status in _ACTIVE)
        elif self._filter == "done":
            row.setVisible(status not in _ACTIVE)
        else:
            row.setVisible(True)

    def _update_count(self) -> None:
        total = len(self._rows)
        active = sum(1 for row in self._rows.values() if row.record.status in _ACTIVE)
        if total == 0:
            self.count_label.setText("لا توجد تنزيلات حتى الآن")
        else:
            text = f"{ar_count(total)} في السجل"
            if active:
                text += f"  •  {ar_count(active)} نشط"
            self.count_label.setText(text)
        self.empty.setVisible(total == 0)
        self.list_widget.setVisible(total > 0)
