"""Persistent download history with atomic writes."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from .constants import HISTORY_FILENAME
from .logging_setup import get_logger
from .models import DownloadRecord
from .paths import user_data_dir

log = get_logger("history")


class HistoryStore:
    def __init__(self, path: Path | None = None):
        self.path = path or (user_data_dir() / HISTORY_FILENAME)
        self._records: list[DownloadRecord] = self._load()

    @property
    def records(self) -> list[DownloadRecord]:
        return list(self._records)

    def _load(self) -> list[DownloadRecord]:
        if not self.path.is_file():
            return []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                return [DownloadRecord.from_dict(item) for item in raw if isinstance(item, dict)]
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            log.warning("Could not read download history (%s)", exc)
        return []

    def _persist(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=str(self.path.parent), prefix="history-", suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump([r.to_dict() for r in self._records], handle, indent=2, ensure_ascii=False)
            os.replace(tmp_name, self.path)
        except OSError as exc:
            log.error("Could not save download history: %s", exc)

    def add(self, record: DownloadRecord) -> None:
        self._records.insert(0, record)
        self._persist()

    def update(self, record: DownloadRecord) -> None:
        for index, existing in enumerate(self._records):
            if existing.id == record.id:
                self._records[index] = record
                break
        self._persist()

    def remove(self, record_id: str) -> None:
        self._records = [r for r in self._records if r.id != record_id]
        self._persist()

    def clear(self) -> None:
        self._records = []
        self._persist()

    def clear_completed(self) -> None:
        self._records = [
            r for r in self._records if r.status not in ("completed", "cancelled", "failed")
        ]
        self._persist()

    def active_records(self) -> list[DownloadRecord]:
        return [r for r in self._records if r.status in ("queued", "downloading", "paused")]
