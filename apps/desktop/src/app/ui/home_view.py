"""Home page: the Arabic RTL paste → type → quality → download flow."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..constants import MEDIA_PLAYLIST, STATUS_CANCELLED, STATUS_COMPLETED, STATUS_FAILED
from ..core.format_logic import human_duration
from ..models import DownloadRequest, Platform
from .icons import icon
from .text import ar_count, ar_mode, ar_quality_label
from .widgets import (
    PlaylistItemRow,
    ProgressPanel,
    QualityRow,
    ThumbnailView,
    section_label,
    tool_button,
)


_QualityRow = QualityRow


class HomeView(QWidget):
    paste_requested = Signal()
    analyze_requested = Signal(str)
    download_requested = Signal(object)
    cancel_record = Signal(str)
    pause_record = Signal(str)
    open_file = Signal(str)
    open_folder = Signal(str)
    retry_record = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Root")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self._media = None
        self._mode = "video"
        self._selected: dict[str, object] = {}
        self._active_record_id: str | None = None
        self._last_record = None
        self._item_rows: list[PlaylistItemRow] = []
        self._quality_rows: list[_QualityRow] = []

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        outer.addWidget(scroll)

        self.container = QWidget()
        self.container.setMaximumWidth(880)
        layout = QVBoxLayout(self.container)
        layout.setContentsMargins(36, 30, 36, 28)
        layout.setSpacing(16)
        scroll.setWidget(self.container)

        # ---------- hero / URL ----------
        hero = QFrame()
        hero.setObjectName("Hero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(28, 26, 28, 26)
        hero_layout.setSpacing(12)
        layout.addWidget(hero)

        heading = QLabel("حمّل ما تريد بسهولة")
        heading.setObjectName("Heading")
        hero_layout.addWidget(heading)
        subtitle = QLabel("ضع رابط الفيديو أو الصوت وسنتولى الباقي.")
        subtitle.setObjectName("HeadingMuted")
        hero_layout.addWidget(subtitle)
        hero_layout.addSpacing(8)

        self.input_widget = QWidget()
        input_layout = QVBoxLayout(self.input_widget)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(10)

        input_row = QHBoxLayout()
        input_row.setSpacing(8)
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("الصق رابط الفيديو أو الصوت هنا...")
        self.url_edit.setMinimumHeight(46)
        self.url_edit.returnPressed.connect(self._emit_url)
        input_row.addWidget(self.url_edit, 1)
        self.paste_button = QPushButton("لصق")
        self.paste_button.setIcon(icon("paste"))
        self.paste_button.setToolTip("لصق الرابط من الحافظة")
        self.paste_button.setMinimumHeight(46)
        self.paste_button.clicked.connect(self.paste_requested.emit)
        input_row.addWidget(self.paste_button)
        input_layout.addLayout(input_row)

        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        self.analyze_button = QPushButton("تحليل الرابط")
        self.analyze_button.setObjectName("Accent")
        self.analyze_button.setIcon(icon("analyze", "#FFFFFF"))
        self.analyze_button.setMinimumHeight(46)
        self.analyze_button.clicked.connect(self._emit_url)
        action_row.addWidget(self.analyze_button, 1)

        # Always reachable once a link has been analysed: lets the user start a
        # second link while a download is running or after it has finished.
        self.new_link_button = QPushButton("تنزيل جديد")
        self.new_link_button.setIcon(icon("refresh"))
        self.new_link_button.setMinimumHeight(46)
        self.new_link_button.setToolTip("إدخال رابط آخر دون إغلاق البرنامج")
        self.new_link_button.clicked.connect(self._start_new_link)
        self.new_link_button.hide()
        action_row.addWidget(self.new_link_button)
        input_layout.addLayout(action_row)
        hero_layout.addWidget(self.input_widget)

        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        self.platform_badge = QLabel()
        self.platform_badge.setObjectName("Badge")
        self.platform_badge.hide()
        status_row.addWidget(self.platform_badge)
        self.clipboard_hint = QPushButton()
        self.clipboard_hint.setObjectName("Quiet")
        self.clipboard_hint.setToolTip("لصق الرابط المنسوخ")
        self.clipboard_hint.hide()
        self.clipboard_hint.clicked.connect(self.paste_requested.emit)
        status_row.addWidget(self.clipboard_hint)
        status_row.addStretch(1)
        self.analysis_label = QLabel("")
        self.analysis_label.setObjectName("Muted")
        status_row.addWidget(self.analysis_label)
        self.analysis_spinner = QProgressBar()
        self.analysis_spinner.setRange(0, 0)
        self.analysis_spinner.setFixedWidth(80)
        self.analysis_spinner.setFixedHeight(5)
        self.analysis_spinner.setTextVisible(False)
        self.analysis_spinner.hide()
        status_row.addWidget(self.analysis_spinner)
        hero_layout.addLayout(status_row)

        self.error_label = QLabel("")
        self.error_label.setObjectName("Error")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        hero_layout.addWidget(self.error_label)

        # ---------- media preview ----------
        self.media_panel = QFrame()
        self.media_panel.setObjectName("Card")
        media_layout = QVBoxLayout(self.media_panel)
        media_layout.setContentsMargins(20, 18, 20, 18)
        media_layout.setSpacing(12)
        layout.addWidget(self.media_panel)

        top = QHBoxLayout()
        top.setSpacing(14)
        self.thumbnail = ThumbnailView()
        top.addWidget(self.thumbnail)
        info_col = QVBoxLayout()
        info_col.setSpacing(6)
        self.media_title = QLabel("")
        self.media_title.setObjectName("Title")
        self.media_title.setWordWrap(True)
        self.media_title.setMinimumWidth(0)
        info_col.addWidget(self.media_title)
        self.media_meta = QLabel("")
        self.media_meta.setObjectName("Muted")
        self.media_meta.setWordWrap(True)
        info_col.addWidget(self.media_meta)
        self.media_platform = QLabel("")
        self.media_platform.setObjectName("Badge")
        self.media_platform.setAlignment(Qt.AlignmentFlag.AlignRight)
        info_col.addWidget(self.media_platform)
        info_col.addStretch(1)
        top.addLayout(info_col, 1)
        media_layout.addLayout(top)

        self.playlist_section = QWidget()
        self.playlist_section.setMinimumWidth(0)
        playlist_layout = QVBoxLayout(self.playlist_section)
        playlist_layout.setContentsMargins(0, 0, 0, 0)
        playlist_layout.setSpacing(6)
        playlist_head = QHBoxLayout()
        self.playlist_label = section_label("قائمة التشغيل")
        playlist_head.addWidget(self.playlist_label)
        playlist_head.addStretch(1)
        select_all = QPushButton("تحديد الكل")
        select_all.setObjectName("Quiet")
        select_all.clicked.connect(lambda: self._set_all_items(True))
        deselect_all = QPushButton("إلغاء الكل")
        deselect_all.setObjectName("Quiet")
        deselect_all.clicked.connect(lambda: self._set_all_items(False))
        playlist_head.addWidget(select_all)
        playlist_head.addWidget(deselect_all)
        playlist_layout.addLayout(playlist_head)
        self.playlist_list = QVBoxLayout()
        self.playlist_list.setSpacing(0)
        playlist_layout.addLayout(self.playlist_list)
        self.playlist_section.hide()
        media_layout.addWidget(self.playlist_section)

        self.notes_label = QLabel("")
        self.notes_label.setObjectName("Muted")
        self.notes_label.setWordWrap(True)
        self.notes_label.hide()
        media_layout.addWidget(self.notes_label)
        self.media_panel.hide()

        # ---------- type + quality ----------
        self.options_panel = QWidget()
        self.options_panel.setMinimumWidth(0)
        options_layout = QVBoxLayout(self.options_panel)
        options_layout.setContentsMargins(4, 0, 4, 0)
        options_layout.setSpacing(10)
        layout.addWidget(self.options_panel)

        options_layout.addWidget(section_label("نوع التحميل"))
        type_row = QHBoxLayout()
        type_row.setSpacing(8)
        self.video_button = tool_button("فيديو", "video", "Mode")
        self.audio_button = tool_button("صوت", "music", "Mode")
        self.video_button.setToolTip("تنزيل الفيديو بالجودة المختارة")
        self.audio_button.setToolTip("استخراج الصوت فقط")
        self.video_button.clicked.connect(lambda: self._set_mode("video"))
        self.audio_button.clicked.connect(lambda: self._set_mode("audio"))
        type_row.addWidget(self.video_button)
        type_row.addWidget(self.audio_button)
        type_row.addStretch(1)
        options_layout.addLayout(type_row)

        options_layout.addWidget(section_label("الجودة المتاحة"))
        self.quality_container = QVBoxLayout()
        self.quality_container.setSpacing(6)
        options_layout.addLayout(self.quality_container)

        download_row = QHBoxLayout()
        self.download_button = QPushButton("بدء التحميل")
        self.download_button.setObjectName("Accent")
        self.download_button.setIcon(icon("download", "#FFFFFF"))
        self.download_button.setMinimumWidth(230)
        self.download_button.setMinimumHeight(46)
        self.download_button.clicked.connect(self._start_download)
        download_row.addWidget(self.download_button)
        download_row.addStretch(1)
        options_layout.addLayout(download_row)
        self.options_panel.hide()

        # ---------- progress / success ----------
        self.progress_panel = ProgressPanel()
        self.progress_panel.cancel_clicked.connect(self._on_cancel)
        self.progress_panel.pause_clicked.connect(self._on_pause)
        self.progress_panel.retry_clicked.connect(self._on_retry)
        layout.addWidget(self.progress_panel)
        self.progress_panel.hide()

        self.success_panel = QFrame()
        self.success_panel.setObjectName("Card")
        success_layout = QVBoxLayout(self.success_panel)
        success_layout.setContentsMargins(20, 18, 20, 18)
        success_layout.setSpacing(10)
        success_head = QHBoxLayout()
        check = QLabel()
        check.setPixmap(icon("check", "#167A54", 24).pixmap(24, 24))
        success_head.addWidget(check)
        success_text = QLabel("اكتمل التحميل")
        success_text.setObjectName("Success")
        success_head.addWidget(success_text)
        success_head.addStretch(1)
        success_layout.addLayout(success_head)
        self.saved_label = QLabel("")
        self.saved_label.setObjectName("Muted")
        self.saved_label.setWordWrap(True)
        success_layout.addWidget(self.saved_label)
        success_actions = QHBoxLayout()
        self.open_file_button = QPushButton("فتح الملف")
        self.open_file_button.setIcon(icon("open"))
        self.open_file_button.clicked.connect(self._on_open_file)
        self.open_folder_button = QPushButton("فتح المجلد")
        self.open_folder_button.setIcon(icon("folder"))
        self.open_folder_button.clicked.connect(self._on_open_folder)
        again = QPushButton("تنزيل جديد")
        again.setObjectName("Quiet")
        again.clicked.connect(self._start_new_link)
        for button in (self.open_file_button, self.open_folder_button, again):
            success_actions.addWidget(button)
        success_actions.addStretch(1)
        success_layout.addLayout(success_actions)
        layout.addWidget(self.success_panel)
        self.success_panel.hide()

        layout.addStretch(1)

    # ---- public API used by MainWindow ----
    def set_detected(self, provider) -> None:
        if provider:
            self.platform_badge.setText(f"تم اكتشاف {provider.display_name}")
            self.platform_badge.show()
        else:
            self.platform_badge.hide()

    def set_clipboard_hint(self, provider) -> None:
        if provider:
            self.clipboard_hint.setText(
                "يوجد رابط منسوخ، هل تريد لصقه؟  ·  لصق الرابط"
            )
            self.clipboard_hint.show()
        else:
            self.clipboard_hint.hide()

    def show_analysis_started(self) -> None:
        self.error_label.hide()
        self.analysis_label.setText("جارٍ تحليل الرابط…")
        self.analysis_spinner.show()
        self.analyze_button.setEnabled(False)
        self.media_panel.hide()
        self.options_panel.hide()
        self.progress_panel.hide()
        self.success_panel.hide()

    def show_error(self, message: str) -> None:
        self.analysis_label.setText("")
        self.analysis_spinner.hide()
        self.analyze_button.setEnabled(True)
        self.error_label.setText(message)
        self.error_label.show()
        self.media_panel.hide()
        self.options_panel.hide()

    def show_media(self, info, default_mode: str, default_quality: str) -> None:
        self._media = info
        self._active_record_id = None
        self.analysis_label.setText("")
        self.analysis_spinner.hide()
        self.analyze_button.setEnabled(True)
        self.error_label.hide()
        self.new_link_button.show()
        self.input_widget.hide()
        self.progress_panel.hide()
        self.success_panel.hide()

        self.thumbnail.set_url(info.thumbnail)
        self.media_title.setText(info.title)
        meta_parts = []
        if info.duration:
            meta_parts.append(human_duration(info.duration))
        if info.media_kind == MEDIA_PLAYLIST and info.playlist:
            count = info.playlist.count
            meta_parts.append(f"قائمة تشغيل · {ar_count(count)}")
            self.media_meta.setText("  •  ".join(meta_parts))
            self.playlist_label.setText(f"قائمة التشغيل · {ar_count(count)}")
            self._populate_playlist(info)
        else:
            meta_parts.append("ملف مفرد")
            self.media_meta.setText("  •  ".join(meta_parts))
            self.playlist_section.hide()
        self.media_platform.setText(Platform.DISPLAY.get(info.platform, info.platform))
        self.media_panel.show()

        if info.notes:
            self.notes_label.setText("ملاحظة: " + " ".join(info.notes))
            self.notes_label.show()
        else:
            self.notes_label.hide()

        self.video_button.setVisible(bool(info.video_options))
        self.audio_button.setVisible(bool(info.audio_options))
        if default_mode == "audio" and info.audio_options:
            self._mode = "audio"
        elif info.video_options:
            self._mode = "video"
        else:
            self._mode = "audio"
        self._set_mode(self._mode)

        for mode, options in (("video", info.video_options), ("audio", info.audio_options)):
            if not options:
                self._selected[mode] = None
                continue
            if default_quality == "lowest":
                self._selected[mode] = options[0]
            else:
                self._selected[mode] = next(
                    (o for o in options if o.is_best), options[-1]
                )
        self._populate_qualities()
        self.options_panel.show()

    def set_active_record(self, record_id: str) -> None:
        self._active_record_id = record_id
        self.new_link_button.show()
        self.options_panel.hide()
        self.progress_panel.show()
        self.progress_panel.pause_button.show()
        self.progress_panel.cancel_button.show()
        self.progress_panel.retry_button.hide()
        self.success_panel.hide()

    def update_record(self, record) -> None:
        if record.id != self._active_record_id:
            return
        self._last_record = record
        if record.status in (STATUS_COMPLETED, STATUS_FAILED, STATUS_CANCELLED):
            self._finish_ui(record)
        else:
            self.progress_panel.update_from_record(record)

    def reset(self) -> None:
        self._media = None
        self._active_record_id = None
        self.url_edit.clear()
        self.error_label.hide()
        self.analysis_label.setText("")
        self.analysis_spinner.hide()
        self.analyze_button.setEnabled(True)
        self.new_link_button.hide()
        self.input_widget.show()
        self.media_panel.hide()
        self.options_panel.hide()
        self.progress_panel.hide()
        self.success_panel.hide()
        self.thumbnail.clear_image()
        self.set_detected(None)
        self.clipboard_hint.hide()

    # ---- internal slots ----
    def _start_new_link(self) -> None:
        """Return to the empty input state so another link can be analysed."""
        self.reset()
        self.url_edit.setFocus()

    def _emit_url(self) -> None:
        self.analyze_requested.emit(self.url_edit.text().strip())

    def _set_mode(self, mode: str) -> None:
        self._mode = mode
        self.video_button.setObjectName("ModeActive" if mode == "video" else "Mode")
        self.audio_button.setObjectName("ModeActive" if mode == "audio" else "Mode")
        for button in (self.video_button, self.audio_button):
            button.style().polish(button)
        self._populate_qualities()

    def _populate_qualities(self) -> None:
        while self.quality_container.count():
            item = self.quality_container.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._quality_rows = []
        if not self._media:
            return
        options = (
            self._media.video_options
            if self._mode == "video"
            else self._media.audio_options
        )
        selected = self._selected.get(self._mode)
        for option in options:
            row = _QualityRow(option)
            row.set_selected(selected is option)
            row.clicked.connect(self._on_quality)
            self.quality_container.addWidget(row)
            self._quality_rows.append(row)
        self._update_download_button()

    def _on_quality(self, option) -> None:
        self._selected[self._mode] = option
        for row in self._quality_rows:
            row.set_selected(row.option is option)
        self._update_download_button()

    def _update_download_button(self) -> None:
        option = self._selected.get(self._mode)
        if not option or not self._media:
            self.download_button.setEnabled(False)
            self.download_button.setText("بدء التحميل")
            return
        quality = ar_quality_label(option)
        if self._media.playlist:
            count = len(self._media.playlist.selected_items)
            if count == 0:
                self.download_button.setEnabled(False)
                self.download_button.setText("اختر عناصر قائمة التشغيل")
                return
            self.download_button.setEnabled(True)
            self.download_button.setText(
                f"بدء التحميل · {ar_count(count)} · {quality}"
            )
            return
        self.download_button.setEnabled(True)
        self.download_button.setText(
            f"بدء التحميل · {ar_mode(self._mode)} · {quality}"
        )

    def _populate_playlist(self, info) -> None:
        while self.playlist_list.count():
            item = self.playlist_list.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._item_rows = []
        for entry in info.playlist.items:
            row = PlaylistItemRow(entry)
            row.toggled.connect(self._on_item_toggled)
            self.playlist_list.addWidget(row)
            self._item_rows.append(row)
        self.playlist_section.show()

    def _on_item_toggled(self, item, checked: bool) -> None:
        item.selected = checked
        self._update_download_button()

    def _set_all_items(self, checked: bool) -> None:
        if not self._media or not self._media.playlist:
            return
        for item in self._media.playlist.items:
            item.selected = checked
        for row in self._item_rows:
            row.set_checked(checked)
        self._update_download_button()

    def _start_download(self) -> None:
        if not self._media:
            return
        option = self._selected.get(self._mode)
        if not option:
            return
        items = self._media.playlist.selected_items if self._media.playlist else []
        self.download_requested.emit(DownloadRequest(self._media, self._mode, option, items))

    def _on_cancel(self) -> None:
        if self._active_record_id:
            self.cancel_record.emit(self._active_record_id)

    def _on_retry(self) -> None:
        if self._active_record_id:
            self.retry_record.emit(self._active_record_id)
            self.progress_panel.retry_button.hide()
            self.progress_panel.pause_button.show()
            self.progress_panel.cancel_button.show()

    def _on_open_file(self) -> None:
        if self._last_record and self._last_record.output_path:
            self.open_file.emit(self._last_record.output_path)

    def _on_open_folder(self) -> None:
        if self._last_record and self._last_record.output_path:
            self.open_folder.emit(self._last_record.output_path)

    def _on_pause(self) -> None:
        if self._active_record_id:
            self.pause_record.emit(self._active_record_id)

    def _finish_ui(self, record) -> None:
        self.progress_panel.set_finished(record)
        if record.status == STATUS_COMPLETED:
            self.saved_label.setText(record.output_path)
            self.open_file_button.setEnabled(True)
            self.open_folder_button.setEnabled(True)
            self.success_panel.show()
        else:
            self.saved_label.setText(record.error or "لم يكتمل التحميل.")
            self.open_file_button.setEnabled(False)
            self.open_folder_button.setEnabled(False)
            if record.status == STATUS_FAILED:
                self.progress_panel.retry_button.show()
                self.progress_panel.pause_button.hide()
                self.progress_panel.cancel_button.hide()
            self.success_panel.hide()
