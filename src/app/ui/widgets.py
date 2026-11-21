"""Reusable, lightweight Arabic UI components."""

from __future__ import annotations

from PySide6.QtCore import QByteArray, Qt, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..constants import STATUS_CANCELLED, STATUS_COMPLETED, STATUS_FAILED, STATUS_PAUSED
from ..core.format_logic import human_duration, human_size
from .icons import icon
from .text import ar_quality_detail, ar_quality_label, ar_status, elide_text


_network: QNetworkAccessManager | None = None


def _nam() -> QNetworkAccessManager:
    global _network
    if _network is None:
        _network = QNetworkAccessManager()
    return _network


def tool_button(text: str, icon_name: str = "", object_name: str = "") -> QToolButton:
    button = QToolButton()
    button.setText(text)
    if icon_name:
        button.setIcon(icon(icon_name))
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
    if object_name:
        button.setObjectName(object_name)
    return button


class ThumbnailView(QLabel):
    """Async thumbnail with a brand placeholder; never blocks the GUI thread."""

    def __init__(self, width: int = 168, height: int = 96, parent: QWidget | None = None):
        super().__init__(parent)
        self.setFixedSize(width, height)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setObjectName("Thumb")
        self._reply: QNetworkReply | None = None
        self._token = 0
        self.clear_image()

    def clear_image(self) -> None:
        self._token += 1
        if self._reply is not None:
            self._reply.abort()
            self._reply.deleteLater()
            self._reply = None
        self.setPixmap(icon("video", "#9AA8BA", 34).pixmap(34, 34))

    def set_url(self, url: str | None) -> None:
        self.clear_image()
        if not url:
            return
        token = self._token
        request = QNetworkRequest(url)
        reply = _nam().get(request)
        self._reply = reply
        reply.finished.connect(lambda: self._on_finished(reply, token))

    def _on_finished(self, reply: QNetworkReply, token: int) -> None:
        if token != self._token:
            reply.deleteLater()
            return
        data: QByteArray = reply.readAll()
        reply.deleteLater()
        if self._reply is reply:
            self._reply = None
        if not data:
            return
        image = QImage.fromData(data)
        if image.isNull():
            return
        scaled = image.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.setPixmap(QPixmap.fromImage(scaled))


class QualityRow(QFrame):
    clicked = Signal(object)

    def __init__(self, option, parent: QWidget | None = None):
        super().__init__(parent)
        self.option = option
        self.setObjectName("QualityRow")
        self.setProperty("selected", "false")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(0)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)

        self.radio = QRadioButton(self)
        self.radio.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.radio.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.radio)

        text = QVBoxLayout()
        text.setSpacing(2)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        self.title = QLabel(ar_quality_label(option))
        self.title.setObjectName("Title")
        self.title.setMinimumWidth(0)
        title_row.addWidget(self.title)
        if option.is_best:
            best = QLabel("الأفضل")
            best.setObjectName("Best")
            title_row.addWidget(best)
        title_row.addStretch(1)
        text.addLayout(title_row)
        self.detail = QLabel(ar_quality_detail(option.detail))
        self.detail.setObjectName("Hint")
        text.addWidget(self.detail)
        layout.addLayout(text, 1)

        self.size = QLabel(human_size(option.size_bytes))
        self.size.setObjectName("Muted")
        layout.addWidget(self.size)

    def set_selected(self, selected: bool) -> None:
        self.radio.setChecked(selected)
        self.setProperty("selected", "true" if selected else "false")
        self.style().polish(self)

    def mousePressEvent(self, event) -> None:  # noqa: N802 - Qt convention
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.option)
        super().mousePressEvent(event)


class PlaylistItemRow(QWidget):
    toggled = Signal(object, bool)

    def __init__(self, item, parent: QWidget | None = None):
        super().__init__(parent)
        self.item = item
        self.setMinimumWidth(0)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 5, 8, 5)
        layout.setSpacing(10)
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(item.selected)
        self.checkbox.stateChanged.connect(
            lambda state: self.toggled.emit(
                self.item, state == Qt.CheckState.Checked.value
            )
        )
        layout.addWidget(self.checkbox)
        index = QLabel(str(item.index))
        index.setObjectName("Muted")
        index.setFixedWidth(24)
        layout.addWidget(index)
        title = QLabel(elide_text(item.title, 62))
        title.setToolTip(str(item.title))
        title.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        title.setMinimumWidth(0)
        layout.addWidget(title, 1)
        duration = QLabel(human_duration(item.duration))
        duration.setObjectName("Muted")
        layout.addWidget(duration)

    def set_checked(self, checked: bool) -> None:
        self.checkbox.setChecked(checked)


class ProgressPanel(QFrame):
    cancel_clicked = Signal()
    pause_clicked = Signal()
    retry_clicked = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Panel")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        header = QHBoxLayout()
        self.status = QLabel("جارٍ التحميل…")
        self.status.setObjectName("SubHeading")
        header.addWidget(self.status)
        header.addStretch(1)
        self.percent = QLabel("0%")
        self.percent.setObjectName("SubHeading")
        header.addWidget(self.percent)
        layout.addLayout(header)

        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setValue(0)
        layout.addWidget(self.bar)

        details = QHBoxLayout()
        details.setSpacing(14)
        self.size_label = QLabel("")
        self.size_label.setObjectName("Muted")
        self.speed_label = QLabel("")
        self.speed_label.setObjectName("Muted")
        self.eta_label = QLabel("")
        self.eta_label.setObjectName("Muted")
        for label in (self.size_label, self.speed_label, self.eta_label):
            label.setMinimumWidth(0)
            details.addWidget(label)
        details.addStretch(1)
        layout.addLayout(details)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.pause_button = QPushButton("إيقاف مؤقت")
        self.pause_button.setIcon(icon("pause"))
        self.pause_button.setToolTip("إيقاف مؤقت أو متابعة التحميل")
        self.pause_button.clicked.connect(self.pause_clicked.emit)
        self.cancel_button = QPushButton("إلغاء")
        self.cancel_button.setIcon(icon("close"))
        self.cancel_button.setToolTip("إلغاء التحميل الحالي")
        self.cancel_button.clicked.connect(self.cancel_clicked.emit)
        self.retry_button = QPushButton("إعادة المحاولة")
        self.retry_button.setIcon(icon("refresh"))
        self.retry_button.setToolTip("إعادة محاولة التحميل")
        self.retry_button.hide()
        self.retry_button.clicked.connect(self.retry_clicked.emit)
        for button in (self.pause_button, self.cancel_button, self.retry_button):
            actions.addWidget(button)
        actions.addStretch(1)
        layout.addLayout(actions)

    def update_from_record(self, record) -> None:
        percent = int(max(0.0, min(1.0, record.progress)) * 100)
        self.bar.setValue(percent * 10)
        self.percent.setText(f"{percent}%")
        if record.status == STATUS_PAUSED:
            self.status.setText("موقوف مؤقتًا")
            self.pause_button.setText("متابعة")
            self.pause_button.setIcon(icon("play"))
        else:
            self.status.setText(record.error or "جارٍ التحميل…")
            self.pause_button.setText("إيقاف مؤقت")
            self.pause_button.setIcon(icon("pause"))

        if record.total_bytes:
            self.size_label.setText(
                f"{human_size(record.downloaded_bytes)} / {human_size(record.total_bytes)}"
            )
        elif record.downloaded_bytes:
            self.size_label.setText(human_size(record.downloaded_bytes))
        else:
            self.size_label.setText("")
        self.speed_label.setText(
            f"{human_size(record.speed)}/ث" if record.speed else ""
        )
        self.eta_label.setText(
            f"المتبقي: {human_duration(record.eta)}" if record.eta else ""
        )

    def set_finished(self, record) -> None:
        self.bar.setValue(1000)
        self.percent.setText("100%")
        if record.status == STATUS_COMPLETED:
            self.status.setText("اكتمل التحميل")
        elif record.status == STATUS_CANCELLED:
            self.status.setText("أُلغي التحميل")
        elif record.status == STATUS_FAILED:
            self.status.setText("فشل التحميل")
        else:
            self.status.setText(ar_status(record))
        self.pause_button.hide()
        self.cancel_button.hide()


def section_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("SubHeading")
    return label
