"""Build the self-contained, portable Windows release with PyInstaller One-Folder.

Usage:
    py -3.12 build/build_portable.py

Result (relative to the project folder):
    dist/LinkToClip_Windows/LinkToClip_Windows.exe
    LinkToClip_Windows_Portable.zip
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
APP_FOLDER = DIST / "LinkToClip_Windows"
WORK = ROOT / "build" / "pyinstaller-work"
ARCHIVE = ROOT / "LinkToClip_Windows_Portable.zip"
EXE_NAME = "LinkToClip_Windows.exe"


def generate_icon() -> Path:
    """Derive the Windows icon from the transparent logo, preserving its identity."""
    assets = ROOT / "assets"
    assets.mkdir(exist_ok=True)
    target = assets / "app.ico"
    source = next(
        (
            candidate
            for candidate in (assets / "logo.png", assets / "logo_transparent.png", assets / "logo.jpg")
            if candidate.is_file()
        ),
        None,
    )
    if source is None:
        if target.exists():
            return target
        raise SystemExit(f"Missing brand logo in {assets}")

    try:
        from PIL import Image
    except ImportError:
        if target.exists():
            return target
        raise SystemExit("Pillow is required to generate assets/app.ico (pip install Pillow).")

    with Image.open(source) as image:
        logo = image.convert("RGBA")
        if logo.width != logo.height:
            side = min(logo.size)
            left = (logo.width - side) // 2
            top = (logo.height - side) // 2
            logo = logo.crop((left, top, left + side, top + side))
        logo.save(
            target,
            format="ICO",
            sizes=[
                (16, 16),
                (24, 24),
                (32, 32),
                (48, 48),
                (64, 64),
                (128, 128),
                (256, 256),
            ],
        )
    return target


def check_inputs() -> None:
    if not (ROOT / "src" / "main.py").is_file():
        raise SystemExit("src/main.py is missing — run this script from the project folder.")
    for tool in ("ffmpeg.exe", "ffprobe.exe"):
        if not (ROOT / "tools" / tool).is_file():
            raise SystemExit(
                f"Missing tools/{tool}. Run: py -3.12 build/fetch_tools.py"
            )


def run_pyinstaller(icon: Path) -> None:
    if shutil.which("pyinstaller") is None and not (Path(sys.executable).parent / "pyinstaller.exe").exists():
        try:
            import PyInstaller  # noqa: F401
        except ImportError:
            raise SystemExit("PyInstaller is missing. Run: pip install -r requirements-dev.txt")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onedir", "--windowed",
        "--name", "LinkToClip_Windows",
        "--icon", str(icon),
        "--add-data", f"{ROOT / 'assets'}{os.pathsep}assets",
        "--collect-submodules", "yt_dlp",
        "--collect-submodules", "curl_cffi",
        "--hidden-import", "yt_dlp.extractor.youtube",
        "--hidden-import", "yt_dlp.extractor.soundcloud",
        "--hidden-import", "yt_dlp.postprocessor.ffmpeg",
        "--hidden-import", "curl_cffi.requests",
        "--hidden-import", "curl_cffi.const",
        "--exclude-module", "tkinter",
        "--exclude-module", "PIL",
        "--exclude-module", "PySide6.QtWebEngineCore",
        "--exclude-module", "PySide6.QtWebEngineWidgets",
        "--exclude-module", "PySide6.QtQml",
        "--exclude-module", "PySide6.QtQuick",
        "--exclude-module", "PySide6.Qt3DCore",
        "--exclude-module", "PySide6.QtCharts",
        "--exclude-module", "PySide6.QtMultimedia",
        "--distpath", str(DIST),
        "--workpath", str(WORK),
        "--specpath", str(ROOT / "build"),
        str(ROOT / "src" / "main.py"),
    ]
    print("Running PyInstaller One-Folder build…")
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def assemble() -> None:
    APP_FOLDER.mkdir(parents=True, exist_ok=True)
    exe = APP_FOLDER / EXE_NAME
    if not exe.is_file():
        raise SystemExit(f"Expected executable was not created: {exe}")

    tools = APP_FOLDER / "tools"
    tools.mkdir(exist_ok=True)
    for tool in ("ffmpeg.exe", "ffprobe.exe"):
        shutil.copy2(ROOT / "tools" / tool, tools / tool)

    for name in ("README.md", "LICENSE", "THIRD_PARTY_NOTICES.md", "FFMPEG_LICENSE.txt", "VERSION"):
        source = ROOT / name
        if source.is_file():
            shutil.copy2(source, APP_FOLDER / name)
    # Keep assets inside the app folder as well, so the layout is self-explanatory.
    shutil.copytree(ROOT / "assets", APP_FOLDER / "assets", dirs_exist_ok=True)


def make_zip() -> None:
    print(f"Creating {ARCHIVE.name}…")
    if ARCHIVE.exists():
        ARCHIVE.unlink()
    with zipfile.ZipFile(ARCHIVE, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(APP_FOLDER.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(DIST))


def main() -> int:
    check_inputs()
    icon = generate_icon()
    run_pyinstaller(icon)
    assemble()
    make_zip()
    total = sum(p.stat().st_size for p in APP_FOLDER.rglob("*") if p.is_file())
    print("\nBuild complete:")
    print(f"  App folder : {APP_FOLDER}")
    print(f"  Executable : {APP_FOLDER / EXE_NAME}")
    print(f"  Portable ZIP: {ARCHIVE}  ({ARCHIVE.stat().st_size / 1024 / 1024:.1f} MB compressed)")
    print(f"  Uncompressed: {total / 1024 / 1024:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
