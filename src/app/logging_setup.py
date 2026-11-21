"""Structured, rotating file logging for the application."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from .paths import user_data_dir

LOGGER_NAME = "LinkToClip"
_configured = False


def setup_logging() -> logging.Logger:
    global _configured
    logger = logging.getLogger(LOGGER_NAME)
    if _configured:
        return logger

    logger.setLevel(logging.INFO)
    logger.propagate = False
    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(threadName)-18s | %(name)s | %(message)s"
    )

    try:
        log_path = user_data_dir() / "app.log"
        handler = RotatingFileHandler(log_path, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(fmt)
        logger.addHandler(handler)
    except OSError:
        pass

    if sys.stdout is not None:
        # Frozen Windows builds start with cp1252 stdout; Arabic titles would
        # otherwise raise UnicodeEncodeError inside the logging handler.
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, OSError, ValueError):
            pass
        stream = logging.StreamHandler(sys.stdout)
        stream.setFormatter(fmt)
        logger.addHandler(stream)

    _configured = True
    logger.info("Application logging initialised")
    return logger


def get_logger(name: str = "") -> logging.Logger:
    base = setup_logging()
    return base.getChild(name) if name else base


class YtDlpLogAdapter:
    """Adapter so yt-dlp log messages go to our structured log file."""

    def __init__(self, logger: logging.Logger | None = None):
        self._log = logger or get_logger("ytdlp")

    def debug(self, msg: str) -> None:
        text = str(msg)
        # yt-dlp emits download progress as debug messages; they are noise in the log.
        if "[download]" in text and ("%" in text or "ETA" in text):
            return
        self._log.debug(text)

    def info(self, msg: str) -> None:
        self._log.info(str(msg))

    def warning(self, msg: str) -> None:
        self._log.warning(str(msg))

    def error(self, msg: str) -> None:
        self._log.error(str(msg))
