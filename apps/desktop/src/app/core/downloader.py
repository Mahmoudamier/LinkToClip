"""Real, cancellable, queue-based download engine built on yt-dlp.

* Each download runs in a worker thread (GUI stays responsive).
* Pause/resume works between download chunks; cancelled downloads leave their
  partial file in place so yt-dlp can continue via HTTP range requests.
* Playlist items are downloaded sequentially into a folder named after the
  playlist; separate downloads respect the configured concurrency limit.
"""

from __future__ import annotations

import math
import re
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from ..constants import (
    STATUS_CANCELLED,
    STATUS_COMPLETED,
    STATUS_DOWNLOADING,
    STATUS_FAILED,
    STATUS_PAUSED,
    STATUS_QUEUED,
)
from ..extraction.registry import get_provider
from ..logging_setup import get_logger
from ..models import DownloadRecord, DownloadRequest
from .editor_compat import EditorCompatCancelled, ensure_editor_compatible
from .network import resilient_download
from .ytdlp_options import make_base_options

log = get_logger("downloads")

try:
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError
except ImportError:  # pragma: no cover - guarded at startup
    YoutubeDL = None  # type: ignore
    DownloadError = Exception  # type: ignore


class DownloadCancelled(Exception):
    """Raised inside a progress hook to stop yt-dlp cooperatively."""


_INVALID_FILENAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def safe_folder_name(name: str) -> str:
    cleaned = _INVALID_FILENAME.sub("_", str(name)).strip(" .")
    cleaned = re.sub(r"\s+", " ", cleaned)[:110] or "Playlist"
    if cleaned.split(".")[0].upper() in _RESERVED:
        cleaned = "_" + cleaned
    return cleaned


class DownloadTask(QObject):
    """One download, executed on its own daemon thread."""

    progress = Signal(str, float, int, int, float, object, str)  # id, fraction, done, total, speed, eta, status
    item_changed = Signal(str, str, int, int)  # id, item title, index, total
    completed = Signal(str, str)  # id, final path
    failed = Signal(str, str)  # id, message
    cancelled = Signal(str)

    def __init__(self, record: DownloadRecord, request: DownloadRequest, download_dir: str):
        super().__init__()
        self.record = record
        self.request = request
        self.download_dir = Path(download_dir)
        self._cancel = threading.Event()
        self._paused = threading.Event()
        self._last_emit = 0.0
        self._outputs: set[str] = set()
        self._current_title = record.title
        self._completed_items = 0
        self._thread = threading.Thread(target=self._run, name=f"dl-{record.id[:8]}", daemon=True)

    def start(self) -> None:
        self._thread.start()

    # ---- controls (called from the GUI thread) ----
    def request_cancel(self) -> None:
        self._cancel.set()
        self._paused.clear()

    def set_paused(self, paused: bool) -> None:
        if paused:
            self._paused.set()
        else:
            self._paused.clear()

    # ---- worker ----
    def _run(self) -> None:
        try:
            output = self._execute()
            if self._cancel.is_set():
                self.cancelled.emit(self.record.id)
                return
            self.completed.emit(self.record.id, output)
        except DownloadCancelled:
            log.info("Download cancelled: %s", self.record.title)
            self.cancelled.emit(self.record.id)
        except Exception as exc:  # noqa: BLE001 - never let a worker crash the process
            log.exception("Download failed: %s", self.record.title)
            self.failed.emit(self.record.id, self._friendly_error(exc))

    def _check_controls(self) -> None:
        if self._cancel.is_set():
            raise DownloadCancelled()
        while self._paused.is_set() and not self._cancel.is_set():
            time.sleep(0.1)
        if self._cancel.is_set():
            raise DownloadCancelled()

    def _friendly_error(self, exc: Exception) -> str:
        message = str(exc).strip() or exc.__class__.__name__
        provider = get_provider(self.request.info.platform)
        if provider and isinstance(exc, DownloadError):
            message = provider.error_hint(message)
        lowered = message.lower()
        if "ffmpeg" in lowered or "postprocess" in lowered:
            return "مطلوب FFmpeg لهذه الصيغة لكنه غير موجود أو فشل في العمل. جرّب جودة أخرى."
        if "http error 429" in lowered or "rate limit" in lowered or "sign in" in lowered:
            return "قيّدت المنصة هذا الطلب. انتظر دقائق قليلة ثم حاول مرة أخرى."
        if "no space left" in lowered:
            return "لا توجد مساحة كافية في مجلد التنزيلات."
        if (
            "http error 0" in lowered
            or "fragment" in lowered
            or "connection" in lowered
            or "timed out" in lowered
        ):
            return (
                "تعذّر الوصول للمنصة أثناء التحميل. تم الاحتفاظ بالملف الجزئي — "
                "اضغط إعادة المحاولة للمتابعة، أو جرّب شبكة أخرى إذا استمرت المشكلة."
            )
        return "تعذّر إكمال التحميل. تحقّق من الرابط أو جرّب جودة أخرى."

    def _execute(self) -> str:
        if YoutubeDL is None:
            raise RuntimeError("yt-dlp غير مثبت. أعد تثبيت LinkToClip.")

        provider = get_provider(self.request.info.platform)
        folder = self.download_dir
        if self.request.is_playlist and self.request.info.playlist:
            folder = folder / safe_folder_name(self.request.info.playlist.title)
        folder.mkdir(parents=True, exist_ok=True)

        items = self.request.playlist_items if self.request.is_playlist else []
        total_items = len(items) if items else 1
        outputs: list[str] = []

        if items:
            for offset, item in enumerate(items):
                self._check_controls()
                self._completed_items = offset
                self._current_title = item.title
                self.item_changed.emit(self.record.id, item.title, offset + 1, total_items)
                if not item.url:
                    raise RuntimeError(f"عنصر قائمة التشغيل رقم {item.index} ليس له رابط قابل للاستخدام.")
                path = self._download_one(
                    url=item.url,
                    selector=self.request.option.generic_selector or self.request.option.selector,
                    folder=folder,
                    fraction_base=offset / total_items,
                    fraction_span=1 / total_items,
                )
                outputs.append(self._finalize_output(path))
        else:
            path = self._download_one(
                url=self.request.info.url,
                selector=self.request.option.selector,
                folder=folder,
                fraction_base=0.0,
                fraction_span=1.0,
            )
            outputs.append(self._finalize_output(path))

        # Prefer the most plausible final file; never report success without one.
        for candidate in reversed(outputs):
            path = Path(candidate)
            if path.is_file() and path.stat().st_size > 0 and not path.name.endswith(".part"):
                return str(path)
        raise RuntimeError("انتهى التحميل لكن الملف الناتج لم يتم العثور عليه.")

    def _finalize_output(self, path: str) -> str:
        """Make finished videos open correctly in editing programs."""
        if not path or self.request.mode != "video":
            return path
        try:
            return ensure_editor_compatible(
                path,
                on_status=lambda text: self._emit(
                    min(1.0, self._progress_base + self._progress_span * 0.99),
                    0,
                    0,
                    0,
                    None,
                    text,
                ),
                should_cancel=self._cancel.is_set,
            )
        except EditorCompatCancelled:
            raise DownloadCancelled() from None

    def _download_one(
        self,
        url: str,
        selector: str,
        folder: Path,
        fraction_base: float,
        fraction_span: float,
    ) -> str:
        self._outputs.clear()
        self._progress_base = fraction_base
        self._progress_span = fraction_span
        self._stream_count = 2 if self.request.option.needs_merge else 1
        self._stream_index = 0
        self._last_format_id = None
        started = time.time()
        opts = make_base_options()
        opts.update(
            {
                "format": selector,
                "noplaylist": True,
                "continuedl": True,
                "overwrites": True,
                "paths": {"home": str(folder)},
                "outtmpl": {"default": "%(title).160B [%(id)s].%(ext)s"},
                "progress_hooks": [self._progress_hook],
            }
        )
        if self.request.option.needs_merge:
            opts["merge_output_format"] = "mp4"
        if self.request.mode == "audio" and self.request.option.needs_ffmpeg:
            postprocessor = {
                "key": "FFmpegExtractAudio",
                "preferredcodec": self.request.option.ext,
            }
            # "Source" options have no numeric bitrate; let FFmpeg choose the
            # encoder default instead of passing an invented quality number.
            if str(self.request.option.key).isdigit():
                postprocessor["preferredquality"] = str(self.request.option.key)
            opts["postprocessors"] = [postprocessor]

        resilient_download(url, opts)

        # yt-dlp's final hook carries the post-processed path in requested_downloads.
        for candidate in sorted(self._outputs, key=lambda p: Path(p).stat().st_mtime if Path(p).is_file() else 0):
            path = Path(candidate)
            if path.is_file() and path.stat().st_size > 0 and not path.name.endswith(".part"):
                return str(path)

        # Fall back to the most recently written media file in this folder.
        media_suffixes = {".mp3", ".m4a", ".mp4", ".webm", ".mkv", ".opus", ".ogg", ".flac", ".wav", ".aac"}
        recent = [
            p for p in folder.iterdir()
            if p.is_file() and p.suffix.lower() in media_suffixes and p.stat().st_mtime >= started - 2
        ]
        if recent:
            newest = max(recent, key=lambda p: p.stat().st_mtime)
            return str(newest)
        return ""

    def _progress_hook(self, progress: dict) -> None:
        self._check_controls()
        status = progress.get("status")

        info_dict = progress.get("info_dict") or {}
        for requested in info_dict.get("requested_downloads") or []:
            filepath = requested.get("filepath") if isinstance(requested, dict) else None
            if filepath:
                self._outputs.add(str(filepath))
        filename = progress.get("filename")
        if filename:
            self._outputs.add(str(filename))
        final_path = info_dict.get("filepath")
        if final_path:
            self._outputs.add(str(final_path))

        if status == "finished":
            self._emit(1.0, 0, 0, 0, None, "جارٍ إنهاء التحميل…")
            return
        if status != "downloading":
            return

        downloaded = int(progress.get("downloaded_bytes") or 0)
        total = int(progress.get("total_bytes") or progress.get("total_bytes_estimate") or 0)
        speed = float(progress.get("speed") or 0.0)
        eta = progress.get("eta")
        if eta in (None, 0) and speed > 0 and total > downloaded:
            eta = int(math.ceil((total - downloaded) / speed))

        # Separate video + audio streams each emit their own 0-100% sequence.
        # Give each stream an equal slice so the UI never jumps backwards.
        current_format = info_dict.get("format_id")
        if current_format and current_format != self._last_format_id:
            if self._last_format_id is not None and self._stream_index < self._stream_count - 1:
                self._stream_index += 1
            self._last_format_id = current_format
        fraction = min(1.0, max(0.0, downloaded / total)) if total else 0.0
        stream_progress = (self._stream_index + fraction) / self._stream_count
        overall = min(
            1.0, max(0.0, self._progress_base + stream_progress * self._progress_span)
        )
        self._emit(overall, downloaded, total, speed, eta, "جارٍ التحميل…")

    def _emit(self, fraction, done, total, speed, eta, status_text) -> None:
        now = time.monotonic()
        if now - self._last_emit < 0.12 and fraction < 1.0:
            return
        self._last_emit = now
        self.progress.emit(
            self.record.id, float(fraction), int(done), int(total), float(speed), eta, status_text
        )


class DownloadManager(QObject):
    """Owns the download queue, persistent history and all download records."""

    record_added = Signal(object)
    record_updated = Signal(object)
    record_removed = Signal(str)
    queue_changed = Signal()

    def __init__(self, settings_store, history_store, parent: QObject | None = None):
        super().__init__(parent)
        self.settings = settings_store
        self.history = history_store
        self.records: dict[str, DownloadRecord] = {r.id: r for r in history_store.records}
        # Records from a previous session are never left in a "running" state.
        for record in self.records.values():
            if record.status in (STATUS_DOWNLOADING, STATUS_PAUSED, STATUS_QUEUED):
                record.status = STATUS_FAILED
                record.error = "انقطع التحميل عند إغلاق البرنامج. اضغط إعادة المحاولة للمتابعة."
        self._tasks: dict[str, DownloadTask] = {}
        self._requests: dict[str, DownloadRequest] = {}
        self._base_titles: dict[str, str] = {}
        self._queue: list[str] = []
        self._max_concurrent = max(1, min(5, int(self.settings.value.max_concurrent)))

    # ---- public API ----
    @property
    def active_count(self) -> int:
        return len(self._tasks)

    @property
    def pending_count(self) -> int:
        return len(self._queue)

    def enqueue(self, request: DownloadRequest) -> DownloadRecord:
        title = request.info.title
        if request.is_playlist and request.info.playlist:
            title = f"{request.info.playlist.title} ({len(request.playlist_items)} عنصرًا)"
        record = DownloadRecord(
            id=uuid.uuid4().hex,
            title=title,
            url=request.info.url,
            platform=request.info.platform,
            mode=request.mode,
            quality_label=request.option.label,
            format_ext=("mp4" if request.option.needs_merge else request.option.ext).upper(),
            thumbnail=request.info.thumbnail or "",
            playlist_name=request.info.playlist.title if request.info.playlist else "",
            playlist_total=len(request.playlist_items) if request.is_playlist else 0,
        )
        self._register(record, request)
        return record

    def _register(self, record: DownloadRecord, request: DownloadRequest) -> None:
        self.records[record.id] = record
        self._requests[record.id] = request
        self.history.add(record)
        self.record_added.emit(record)
        self._queue.append(record.id)
        self.queue_changed.emit()
        self._pump()

    def cancel(self, record_id: str) -> None:
        task = self._tasks.get(record_id)
        if task:
            task.request_cancel()
            return
        record = self.records.get(record_id)
        if record and record.status == STATUS_QUEUED:
            if record_id in self._queue:
                self._queue.remove(record_id)
            self._set_status(record, STATUS_CANCELLED, "أُلغي قبل البدء.")

    def toggle_pause(self, record_id: str) -> None:
        task = self._tasks.get(record_id)
        record = self.records.get(record_id)
        if not task or not record:
            return
        paused = record.status != STATUS_PAUSED
        task.set_paused(paused)
        self._set_status(record, STATUS_PAUSED if paused else STATUS_DOWNLOADING)

    def retry(self, record_id: str) -> None:
        record = self.records.get(record_id)
        request = self._requests.get(record_id)
        if not record or not request:
            return
        record.status = STATUS_QUEUED
        record.error = ""
        record.progress = 0.0
        record.downloaded_bytes = 0
        record.completed_at = ""
        self.history.update(record)
        self.record_updated.emit(record)
        if record_id not in self._queue:
            self._queue.append(record_id)
        self.queue_changed.emit()
        self._pump()

    def remove(self, record_id: str) -> None:
        self.cancel(record_id)
        self._tasks.pop(record_id, None)
        self._requests.pop(record_id, None)
        self.records.pop(record_id, None)
        self.history.remove(record_id)
        self.record_removed.emit(record_id)

    def clear_history(self) -> None:
        for record_id in list(self.records):
            self.cancel(record_id)
        self._tasks.clear()
        self._requests.clear()
        self._queue.clear()
        self.records.clear()
        self.history.clear()
        self.record_removed.emit("*")
        self.queue_changed.emit()

    def set_max_concurrent(self, value: int) -> None:
        self._max_concurrent = max(1, min(5, int(value)))
        self._pump()

    # ---- internals ----
    def _pump(self) -> None:
        limit = self._max_concurrent
        while len(self._tasks) < limit and self._queue:
            record_id = self._queue.pop(0)
            record = self.records.get(record_id)
            request = self._requests.get(record_id)
            if not record or not request:
                continue
            self._base_titles[record_id] = record.title
            task = DownloadTask(record, request, self.settings.value.download_dir)
            task.progress.connect(self._on_progress)
            task.item_changed.connect(self._on_item_changed)
            task.completed.connect(self._on_completed)
            task.failed.connect(self._on_failed)
            task.cancelled.connect(self._on_cancelled)
            self._tasks[record_id] = task
            self._set_status(record, STATUS_DOWNLOADING)
            task.start()
        self.queue_changed.emit()

    def _record(self, record_id: str) -> DownloadRecord | None:
        return self.records.get(record_id)

    def _set_status(self, record: DownloadRecord, status: str, error: str = "") -> None:
        record.status = status
        record.error = error
        self.history.update(record)
        self.record_updated.emit(record)

    def _finish_task(self, record_id: str) -> None:
        self._tasks.pop(record_id, None)
        self._pump()

    def _on_progress(self, record_id, fraction, done, total, speed, eta, status_text) -> None:
        record = self._record(record_id)
        if not record:
            return
        record.progress = float(fraction)
        record.downloaded_bytes = int(done)
        record.total_bytes = int(total)
        record.speed = float(speed)
        record.eta = int(eta) if eta else None
        if record.status != STATUS_PAUSED:
            record.status = STATUS_DOWNLOADING
            record.error = status_text or ""
        self.history.update(record)
        self.record_updated.emit(record)

    def _on_item_changed(self, record_id, title, index, total) -> None:
        record = self._record(record_id)
        if not record:
            return
        base = self._base_titles.get(record_id, record.title)
        record.title = f"{title}" if total <= 1 else f"{base} · {index}/{total}"
        record.playlist_index = int(index)
        record.playlist_total = int(total)
        self.history.update(record)
        self.record_updated.emit(record)

    def _on_completed(self, record_id, output_path) -> None:
        record = self._record(record_id)
        if not record:
            self._finish_task(record_id)
            return
        path = Path(output_path)
        if not path.is_file() or path.stat().st_size <= 0:
            self._set_status(record, STATUS_FAILED, "انتهى التحميل لكن الملف الناتج غير موجود.")
            self._finish_task(record_id)
            return
        record.output_path = str(path)
        suffix = path.suffix.lstrip(".").upper()
        if suffix:
            record.format_ext = suffix
        record.progress = 1.0
        record.status = STATUS_COMPLETED
        record.completed_at = datetime.now().isoformat(timespec="seconds")
        record.error = ""
        self.history.update(record)
        self.record_updated.emit(record)
        log.info("Downloaded %s -> %s", record.title, path)
        self._finish_task(record_id)

    def _on_failed(self, record_id, message) -> None:
        record = self._record(record_id)
        if record:
            self._set_status(record, STATUS_FAILED, str(message))
        self._finish_task(record_id)

    def _on_cancelled(self, record_id) -> None:
        record = self._record(record_id)
        if record:
            self._set_status(record, STATUS_CANCELLED, "تم الإلغاء. اضغط إعادة المحاولة للمتابعة حيثما أمكن.")
        self._finish_task(record_id)
