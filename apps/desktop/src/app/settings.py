"""Persistent application settings (small, JSON-based, user-specific)."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from .constants import (
    DEFAULT_MAX_CONCURRENT,
    DEFAULT_MODE,
    DEFAULT_QUALITY,
    DEFAULT_THEME,
    MODES,
    SETTINGS_FILENAME,
    THEMES,
)
from .logging_setup import get_logger
from .paths import default_download_dir, user_data_dir

log = get_logger("settings")


@dataclass
class AppSettings:
    download_dir: str = ""
    default_mode: str = DEFAULT_MODE
    default_quality: str = DEFAULT_QUALITY
    theme: str = DEFAULT_THEME
    max_concurrent: int = DEFAULT_MAX_CONCURRENT

    def __post_init__(self) -> None:
        self.sanitize()

    def sanitize(self) -> None:
        if not self.download_dir:
            self.download_dir = str(default_download_dir())
        if self.default_mode not in MODES:
            self.default_mode = DEFAULT_MODE
        if self.default_quality not in ("best", "lowest"):
            self.default_quality = DEFAULT_QUALITY
        if self.theme not in THEMES:
            self.theme = DEFAULT_THEME
        try:
            self.max_concurrent = max(1, min(5, int(self.max_concurrent)))
        except (TypeError, ValueError):
            self.max_concurrent = DEFAULT_MAX_CONCURRENT


class SettingsStore:
    def __init__(self, path: Path | None = None):
        self.path = path or (user_data_dir() / SETTINGS_FILENAME)
        self._value = self._load()

    @property
    def value(self) -> AppSettings:
        return self._value

    def _load(self) -> AppSettings:
        if not self.path.is_file():
            return AppSettings()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            known = {f.name for f in fields(AppSettings)}
            return AppSettings(**{k: v for k, v in data.items() if k in known})
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            log.warning("Could not read settings (%s); using defaults", exc)
            return AppSettings()

    def save(self, **updates) -> AppSettings:
        if updates:
            for key, value in updates.items():
                if hasattr(self._value, key):
                    setattr(self._value, key, value)
            self._value.sanitize()
        data = asdict(self._value)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(dir=str(self.path.parent), prefix="settings-", suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(data, handle, indent=2, ensure_ascii=False)
            os.replace(tmp_name, self.path)
        except OSError as exc:
            log.error("Could not save settings: %s", exc)
        return self._value
