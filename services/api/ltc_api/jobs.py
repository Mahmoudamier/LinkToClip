"""Background download jobs for the web API.

One job = one user request. Downloads run in a small thread pool, write into a
per-job folder, and the finished file is served once and then cleaned up by
:class:`JobStore` (nothing is kept on disk permanently).
"""

from __future__ import annotations

import os
import shutil
import threading
import time
import uuid
import zipfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from ltc_api import paths  # noqa: F401  (registers apps/desktop/src on sys.path)

from app.core.network import resilient_download
from app.core.ytdlp_options import make_base_options

from .analyze import AnalysisError, resolve_download

MEDIA_SUFFIXES = {
    ".mp3", ".m4a", ".mp4", ".webm", ".mkv", ".opus", ".ogg", ".flac", ".wav", ".aac", ".mov",
}

JOB_TTL = int(os.environ.get("LTC_JOB_TTL", "3600"))
MAX_FINISHED_JOBS = int(os.environ.get("LTC_MAX_FINISHED_JOBS", "200"))
MAX_CONCURRENT = int(os.environ.get("LTC_MAX_CONCURRENT", "3"))
MAX_QUEUE = int(os.environ.get("LTC_MAX_QUEUE", "60"))
MAX_FILESIZE = os.environ.get("LTC_MAX_FILESIZE")  # e.g. "800M"; empty = unlimited
WORK_DIR = Path(os.environ.get("LTC_WORK_DIR", Path.home() / ".cache" / "linktoclip-api"))


class DownloadCancelled(Exception):
    """Raised from a yt-dlp progress hook to abort a download."""


@dataclass
class Job:
    id: str
    url: str
    mode: str
    quality: str
    playlist_items: list[int] | None = None

    status: str = "queued"  # queued | analyzing | downloading | packaging | done | failed | cancelled
    stage: str = "في الانتظار…"
    progress: float = 0.0
    downloaded_bytes: int = 0
    total_bytes: int = 0
    speed: float = 0.0
    eta: int | None = None

    title: str = ""
    platform: str = ""
    thumbnail: str = ""
    ext: str = ""
    filename: str = ""
    file_path: str = ""
    size: int = 0
    error: str = ""

    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    finished_at: float | None = None
    cancel_event: threading.Event = field(default_factory=threading.Event)

    def snapshot(self) -> dict:
        return {
            "id": self.id,
            "status": self.status,
            "stage": self.stage,
            "progress": round(self.progress, 4),
            "downloaded_bytes": self.downloaded_bytes,
            "total_bytes": self.total_bytes,
            "speed": round(self.speed, 1),
            "eta": self.eta,
            "title": self.title,
            "platform": self.platform,
            "thumbnail": self.thumbnail,
            "filename": self.filename,
            "size": self.size,
            "error": self.error,
            "file_url": f"/api/jobs/{self.id}/file" if self.status == "done" else None,
        }


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=MAX_CONCURRENT, thread_name_prefix="ltc-dl")
        self._stop = threading.Event()
        WORK_DIR.mkdir(parents=True, exist_ok=True)
        self._janitor = threading.Thread(target=self._cleanup_loop, name="ltc-janitor", daemon=True)
        self._janitor.start()

    # ------------------------------------------------------------- public
    def create(self, url: str, mode: str, quality: str, playlist_items: list[int] | None) -> Job:
        if mode not in ("video", "audio"):
            raise AnalysisError("نوع التحميل غير صالح.")
        with self._lock:
            active = sum(
                1
                for job in self._jobs.values()
                if job.status in ("queued", "analyzing", "downloading", "packaging")
            )
            if active >= MAX_QUEUE:
                raise AnalysisError("الخادم مشغول الآن. حاول بعد قليل.")
            job = Job(id=uuid.uuid4().hex, url=url, mode=mode, quality=quality,
                      playlist_items=playlist_items)
            self._jobs[job.id] = job
        self._executor.submit(self._run, job)
        return job

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            job = self._jobs.get(job_id)
        if job is None:
            return None
        if job.status == "done" and job.finished_at and time.time() - job.finished_at > JOB_TTL:
            return None
        return job

    def cancel(self, job_id: str) -> bool:
        job = self.get(job_id)
        if job is None:
            return False
        job.cancel_event.set()
        job.stage = "جارٍ الإلغاء…"
        return True

    # ------------------------------------------------------------- worker
    def _run(self, job: Job) -> None:
        job.started_at = time.time()
        folder = WORK_DIR / job.id
        try:
            folder.mkdir(parents=True, exist_ok=True)
            job.status = "analyzing"
            job.stage = "جارٍ تحليل الرابط…"
            provider, info, option, is_playlist, _first_url = resolve_download(
                job.url, job.mode, job.quality
            )
            job.platform = provider.key
            job.title = str(info.get("title") or "")
            job.thumbnail = info.get("thumbnail") or ""
            job.ext = option.ext or ""
            self._check(job)

            targets = self._targets(info, is_playlist, job.playlist_items, job.url)
            job.status = "downloading"
            job.stage = "جارٍ التحميل…"
            selector = option.selector
            if is_playlist:
                selector = option.generic_selector or option.selector
                job.stage = f"جارٍ تحميل {len(targets)} عنصرًا…"

            total_items = max(1, len(targets))
            for index, target_url in enumerate(targets):
                self._check(job)
                self._download_one(
                    job,
                    target_url=target_url,
                    selector=selector,
                    option=option,
                    folder=folder,
                    fraction_base=index / total_items,
                    fraction_span=1 / total_items,
                    playlist=is_playlist,
                )

            job.status = "packaging"
            job.stage = "جارٍ تجهيز الملف…"
            files = sorted(
                (
                    path
                    for path in folder.rglob("*")
                    if path.is_file() and path.suffix.lower() in MEDIA_SUFFIXES
                ),
                key=lambda path: path.stat().st_mtime,
            )
            if not files:
                raise AnalysisError("انتهى التحميل لكن الملف الناتج لم يتم العثور عليه.")

            if len(files) == 1:
                result = files[0]
            else:
                result = self._zip(job, files, folder)

            job.file_path = str(result)
            job.filename = result.name
            job.size = result.stat().st_size
            job.progress = 1.0
            job.status = "done"
            job.stage = "جاهز للتحميل"
            job.finished_at = time.time()
        except (AnalysisError,) as exc:
            self._fail(job, str(exc))
        except DownloadCancelled:
            job.status = "cancelled"
            job.stage = "تم الإلغاء"
            job.finished_at = time.time()
            shutil.rmtree(folder, ignore_errors=True)
        except Exception as exc:  # noqa: BLE001 - never let a worker die silently
            self._fail(job, f"تعذّر إتمام التحميل: {exc}")

    def _fail(self, job: Job, message: str) -> None:
        job.status = "failed"
        job.error = message
        job.stage = "فشل"
        job.finished_at = time.time()
        shutil.rmtree(WORK_DIR / job.id, ignore_errors=True)

    def _targets(
        self, info: dict, is_playlist: bool, selected: list[int] | None, url: str
    ) -> list[str]:
        if not is_playlist:
            return [info.get("webpage_url") or info.get("original_url") or url]
        from urllib.parse import urljoin

        base = info.get("webpage_url") or ""
        entries = [entry for entry in (info.get("entries") or []) if isinstance(entry, dict)]
        wanted = set(selected or [])
        urls: list[str] = []
        for position, entry in enumerate(entries, start=1):
            index = int(entry.get("playlist_index") or position)
            if wanted and index not in wanted:
                continue
            url = entry.get("url") or entry.get("webpage_url") or ""
            if url and base:
                url = urljoin(base + "/", url)
            if url:
                urls.append(url)
            if len(urls) >= 100:  # hard cap per job
                break
        if not urls:
            raise AnalysisError("لم يتم اختيار أي عنصر من قائمة التشغيل.")
        return urls

    def _download_one(
        self,
        job: Job,
        *,
        target_url: str,
        selector: str,
        option,
        folder: Path,
        fraction_base: float,
        fraction_span: float,
        playlist: bool,
    ) -> None:
        state = {"base": fraction_base, "span": fraction_span, "streams": 2 if option.needs_merge else 1,
                 "index": 0, "last_format": None}

        def hook(progress: dict) -> None:
            if job.cancel_event.is_set():
                raise DownloadCancelled
            status = progress.get("status")
            if status == "finished":
                job.progress = min(1.0, fraction_base + fraction_span)
                job.stage = "جارٍ الدمج أو التحويل…"
                return
            if status != "downloading":
                return

            downloaded = int(progress.get("downloaded_bytes") or 0)
            total = int(progress.get("total_bytes") or progress.get("total_bytes_estimate") or 0)
            speed = float(progress.get("speed") or 0.0)
            eta = progress.get("eta")
            if not eta and speed > 0 and total > downloaded:
                eta = int((total - downloaded) / speed)

            info_dict = progress.get("info_dict") or {}
            current = info_dict.get("format_id")
            if current and current != state["last_format"]:
                if state["last_format"] is not None and state["index"] < state["streams"] - 1:
                    state["index"] += 1
                state["last_format"] = current

            fraction = min(1.0, max(0.0, downloaded / total)) if total else 0.0
            stream = (state["index"] + fraction) / state["streams"]
            job.progress = min(1.0, fraction_base + stream * fraction_span)
            job.downloaded_bytes = downloaded
            job.total_bytes = total
            job.speed = speed
            job.eta = eta
            job.stage = "جارٍ التحميل…"

        opts = make_base_options()
        opts.update(
            {
                "format": selector,
                "noplaylist": True,
                "continuedl": True,
                "overwrites": True,
                "paths": {"home": str(folder)},
                "outtmpl": {
                    "default": (
                        "%(playlist_index)03d - %(title).120B.%(ext)s"
                        if playlist
                        else "%(title).160B [%(id)s].%(ext)s"
                    )
                },
                "progress_hooks": [hook],
            }
        )
        if MAX_FILESIZE:
            opts["max_filesize"] = _parse_size(MAX_FILESIZE)
        if option.needs_merge:
            opts["merge_output_format"] = "mp4"
        if job.mode == "audio" and option.needs_ffmpeg:
            postprocessor = {"key": "FFmpegExtractAudio", "preferredcodec": option.ext}
            if str(option.key).isdigit():
                postprocessor["preferredquality"] = str(option.key)
            opts["postprocessors"] = [postprocessor]

        resilient_download(target_url, opts)

    def _zip(self, job: Job, files: list[Path], folder: Path) -> Path:
        job.stage = "جارٍ ضغط الملفات…"
        archive = folder / f"{_safe_name(job.title or 'LinkToClip')}.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as handle:
            for path in files:
                handle.write(path, path.relative_to(folder))
        return archive

    def _check(self, job: Job) -> None:
        if job.cancel_event.is_set():
            raise DownloadCancelled

    # ------------------------------------------------------------- janitor
    def _cleanup_loop(self) -> None:
        while not self._stop.wait(60):
            now = time.time()
            with self._lock:
                finished = [
                    job for job in self._jobs.values()
                    if job.finished_at and now - job.finished_at > JOB_TTL
                ]
                for job in finished:
                    self._jobs.pop(job.id, None)
                done = [job for job in self._jobs.values() if job.status == "done"]
                if len(done) > MAX_FINISHED_JOBS:
                    for job in sorted(done, key=lambda item: item.finished_at or 0)[:-MAX_FINISHED_JOBS]:
                        self._jobs.pop(job.id, None)
            for job in finished:
                shutil.rmtree(WORK_DIR / job.id, ignore_errors=True)


def _parse_size(text: str) -> int:
    value = str(text).strip().upper()
    units = {"K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}
    if value and value[-1] in units:
        return int(float(value[:-1]) * units[value[-1]])
    return int(float(value))


def _safe_name(name: str) -> str:
    keep = "-_ ()[]"
    cleaned = "".join(ch for ch in name if ch.isalnum() or ch in keep or ch.isspace())
    return (cleaned.strip() or "LinkToClip")[:80]


store = JobStore()
