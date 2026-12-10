"""Prepare the FFmpeg + FFprobe binaries bundled in the portable builds.

Usage:
    python build/fetch_tools.py            # current platform
    python build/fetch_tools.py --force    # re-copy even if already present

Windows: downloads the official gyan.dev GPL "essentials" ZIP (unchanged).
Linux:   copies the system FFmpeg, or downloads a static GPL build.
macOS:   copies the system FFmpeg (``brew install ffmpeg``) — Apple Silicon and
         Intel both ship a working universal binary that way.

The binaries are NOT committed to git (see .gitignore). See
THIRD_PARTY_NOTICES.md / FFMPEG_LICENSE.txt for the licensing terms.
"""

from __future__ import annotations

import shutil
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
CACHE = ROOT / "build" / "ffmpeg-essentials.zip"
URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"

LINUX_STATIC_URL = (
    "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/"
    "ffmpeg-master-latest-linux64-gpl.tar.xz"
)


def _report(target: Path) -> None:
    print(f"  {target.relative_to(ROOT)} ({target.stat().st_size / 1024 / 1024:.1f} MB)")


def _windows() -> int:
    import requests

    TOOLS.mkdir(parents=True, exist_ok=True)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    if not CACHE.exists():
        print(f"Downloading FFmpeg essentials ({URL})…")
        response = requests.get(URL, timeout=900, stream=True)
        response.raise_for_status()
        with CACHE.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                handle.write(chunk)

    print("Extracting ffmpeg.exe and ffprobe.exe…")
    with zipfile.ZipFile(CACHE) as archive:
        wanted = {"ffmpeg.exe", "ffprobe.exe", "LICENSE"}
        found = False
        for entry in archive.infolist():
            name = Path(entry.filename).name
            if name not in wanted:
                continue
            found = True
            if name == "LICENSE":
                target = ROOT / "FFMPEG_LICENSE.txt"
            else:
                target = TOOLS / name
            with archive.open(entry) as source, target.open("wb") as destination:
                shutil.copyfileobj(source, destination)
            print(f"  {target.relative_to(ROOT)} ({target.stat().st_size / 1024 / 1024:.1f} MB)")
    if not found:
        print("The FFmpeg archive did not contain the expected files.", file=sys.stderr)
        return 1
    return 0


def _copy_system() -> bool:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        return False
    TOOLS.mkdir(parents=True, exist_ok=True)
    for source, name in ((ffmpeg, "ffmpeg"), (ffprobe, "ffprobe")):
        target = TOOLS / name
        shutil.copy2(source, target)
        target.chmod(0o755)
        _report(target)
    return True


def _linux_static() -> int:
    TOOLS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        archive_path = Path(tmp) / "ffmpeg.tar.xz"
        print(f"Downloading static FFmpeg build ({LINUX_STATIC_URL})…")
        with urllib.request.urlopen(LINUX_STATIC_URL, timeout=900) as response, archive_path.open(
            "wb"
        ) as handle:
            shutil.copyfileobj(response, handle)

        with tarfile.open(archive_path) as archive:
            wanted = {"ffmpeg", "ffprobe"}
            found = 0
            for member in archive.getmembers():
                name = Path(member.name).name
                if name not in wanted or not member.isfile():
                    continue
                target = TOOLS / name
                with archive.extractfile(member) as source, target.open("wb") as destination:
                    shutil.copyfileobj(source, destination)
                target.chmod(0o755)
                _report(target)
                found += 1
            if found < 2:
                print("The FFmpeg archive did not contain both binaries.", file=sys.stderr)
                return 1
    return 0


def main() -> int:
    force = "--force" in sys.argv[1:]
    use_system = "--system" in sys.argv[1:]
    tools = [TOOLS / "ffmpeg.exe", TOOLS / "ffprobe.exe"] if sys.platform == "win32" else [
        TOOLS / "ffmpeg",
        TOOLS / "ffprobe",
    ]
    if not force and all(path.is_file() for path in tools):
        print("FFmpeg is already present in tools/ — nothing to do.")
        return 0

    if sys.platform == "win32":
        code = _windows()
    elif sys.platform.startswith("linux") and not use_system:
        # Static builds are self-contained: the packaged app then runs on any
        # distribution, with or without FFmpeg installed.
        try:
            code = _linux_static()
        except Exception as exc:  # noqa: BLE001 - offline builders can still use the system copy
            print(f"Static download failed ({exc}); falling back to the system FFmpeg.")
            code = 0 if _copy_system() else 1
    elif _copy_system():
        code = 0
    elif sys.platform.startswith("linux"):
        code = _linux_static()
    else:
        print(
            "FFmpeg was not found on PATH. Install it first, then re-run:\n"
            "    brew install ffmpeg",
            file=sys.stderr,
        )
        return 1

    if code == 0:
        print("Done. FFmpeg is ready for packaging.")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
