"""Bridge to the desktop code base.

The API does not duplicate any extraction logic: it imports the provider
registry, the yt-dlp option builder and the format/quality logic straight from
``apps/desktop/src``.  That package is named ``app``, so we put its parent on
``sys.path`` before importing it — and this service package is named
``ltc_api`` so the two never collide.

``app.core.__init__`` eagerly imports the Qt-based download manager.  The API
has no GUI toolkit in its image, so we register ``app.core`` as a namespace
package first: submodules such as ``app.core.format_logic`` still load from the
same files, but the Qt import never runs.
"""

from __future__ import annotations

import sys
import types
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DESKTOP_SRC = REPO_ROOT / "apps" / "desktop" / "src"
WEB_DIR = REPO_ROOT / "apps" / "web"

if not (DESKTOP_SRC / "app" / "models.py").is_file():
    raise RuntimeError(
        f"apps/desktop/src not found at {DESKTOP_SRC}. "
        "Run the API from a full checkout of the repository."
    )

if str(DESKTOP_SRC) not in sys.path:
    sys.path.insert(0, str(DESKTOP_SRC))


def _register_qt_free_core() -> None:
    """Expose ``app.core.*`` submodules without importing the Qt downloader."""
    if "app.core" in sys.modules:
        return
    import app  # noqa: F401 - the real package (constants only, no Qt)

    package = types.ModuleType("app.core")
    package.__path__ = [str(DESKTOP_SRC / "app" / "core")]  # type: ignore[attr-defined]
    package.__package__ = "app"
    sys.modules["app.core"] = package
    setattr(sys.modules["app"], "core", package)


_register_qt_free_core()

__all__ = ["REPO_ROOT", "DESKTOP_SRC", "WEB_DIR"]
