"""Download the FFmpeg + FFprobe binaries bundled in the portable build.

Usage:
    py -3.12 build/fetch_tools.py

The binaries are NOT committed to git (see .gitignore). Run this once before
building the portable ZIP. The URL is the official gyan.dev FFmpeg build page;
these are GPL-licensed Windows 64-bit "essentials" builds with FFmpeg and
FFprobe included. See THIRD_PARTY_NOTICES.md / FFMPEG_LICENSE.txt.
"""

from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
CACHE = ROOT / "build" / "ffmpeg-essentials.zip"
URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"


def main() -> int:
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
    print("Done. FFmpeg is ready for packaging.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
