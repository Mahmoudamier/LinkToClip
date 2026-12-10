"""Build the self-contained Linux / macOS release with PyInstaller.

Usage:
    python build/build_unix.py              # build for the current platform
    python build/build_unix.py --skip-appimage

Linux (run on Linux):
    dist/LinkToClip/LinkToClip                 portable folder
    LinkToClip-linux-x86_64.tar.gz             portable archive
    LinkToClip-linux-amd64.deb                 Debian/Ubuntu package
    LinkToClip-linux-x86_64.AppImage           single-file app (best effort)

macOS (run on macOS):
    dist/LinkToClip.app                        application bundle
    LinkToClip-macos-<arch>.zip                zipped bundle (notarisation-ready)

Same UI and same downloader as the Windows build: one code base, three packages.
"""

from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
WORK = ROOT / "build" / "pyinstaller-work-unix"
APP_NAME = "LinkToClip"
ARCH = platform.machine() or "x86_64"


def _read_version() -> str:
    constants = ROOT / "src" / "app" / "constants.py"
    try:
        match = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', constants.read_text(encoding="utf-8"))
        if match:
            return match.group(1)
    except OSError:
        pass
    return "1.0.4"


VERSION = _read_version()

APPIMAGE_TOOL_URL = (
    "https://github.com/AppImage/AppImageKit/releases/download/continuous/"
    "appimagetool-x86_64.AppImage"
)


def check_inputs() -> None:
    if not (ROOT / "src" / "main.py").is_file():
        raise SystemExit("src/main.py is missing — run this script from the project folder.")
    for tool in ("ffmpeg", "ffprobe"):
        if not (ROOT / "tools" / tool).is_file():
            raise SystemExit(f"Missing tools/{tool}. Run: python build/fetch_tools.py")


def generate_icons() -> tuple[Path | None, Path | None]:
    """Return (png_icon, icns_icon) generated from the brand logo when possible."""
    assets = ROOT / "assets"
    source = next(
        (
            candidate
            for candidate in (assets / "logo_transparent.png", assets / "logo.png", assets / "logo.jpg")
            if candidate.is_file()
        ),
        None,
    )
    png = None
    icns = None
    if source is None:
        return png, icns

    try:
        from PIL import Image
    except ImportError:
        Image = None  # type: ignore

    png = assets / "linktoclip.png"
    if Image is not None:
        with Image.open(source) as image:
            logo = image.convert("RGBA")
            side = min(logo.size)
            left = (logo.width - side) // 2
            top = (logo.height - side) // 2
            logo = logo.crop((left, top, left + side, top + side))
            logo.resize((512, 512), Image.LANCZOS).save(png, format="PNG")
    elif source.suffix.lower() == ".png":
        shutil.copy2(source, png)

    if sys.platform == "darwin" and Image is not None:
        iconset = ROOT / "build" / "LinkToClip.iconset"
        if iconset.is_dir():
            shutil.rmtree(iconset)
        iconset.mkdir(parents=True)
        with Image.open(source) as image:
            base = image.convert("RGBA")
            for size in (16, 32, 64, 128, 256, 512):
                base.resize((size, size), Image.LANCZOS).save(iconset / f"icon_{size}x{size}.png")
                base.resize((size * 2, size * 2), Image.LANCZOS).save(
                    iconset / f"icon_{size}x{size}@2x.png"
                )
        target = ROOT / "build" / "LinkToClip.icns"
        result = subprocess.run(
            ["iconutil", "-c", "icns", str(iconset), "-o", str(target)],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            icns = target
        else:
            print(f"iconutil failed ({result.stderr.strip()}); using the default icon.")
    return png, icns


def run_pyinstaller(icon: Path | None) -> None:
    if shutil.which("pyinstaller") is None:
        try:
            import PyInstaller  # noqa: F401
        except ImportError:
            raise SystemExit("PyInstaller is missing. Run: pip install -r requirements-dev.txt")

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onedir", "--windowed",
        "--name", APP_NAME,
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
    if icon is not None:
        cmd[cmd.index("--add-data"):cmd.index("--add-data")] = ["--icon", str(icon)]
    print("Running PyInstaller build…")
    subprocess.run(cmd, cwd=str(ROOT), check=True)


def _bundle_licenses(folder: Path) -> None:
    licenses = folder / "licenses"
    licenses.mkdir(exist_ok=True)
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md", "FFMPEG_LICENSE.txt"):
        source = ROOT / name
        if source.is_file():
            shutil.copy2(source, licenses / name)


def _bundle_tools(folder: Path) -> None:
    tools = folder / "tools"
    tools.mkdir(exist_ok=True)
    for tool in ("ffmpeg", "ffprobe"):
        target = tools / tool
        shutil.copy2(ROOT / "tools" / tool, target)
        target.chmod(0o755)


def _bundle_tools_macos(bundle: Path) -> None:
    """Copy FFmpeg/FFprobe into the .app and make them self-contained.

    Homebrew binaries reference ``/opt/homebrew/...`` paths that a user's Mac
    does not have.  dylibbundler copies every dependency into
    ``Contents/MacOS/tools/lib`` and rewrites the install names, which makes the
    packaged app portable.  Without dylibbundler the app still uses the system
    FFmpeg when one is installed.
    """
    tools = bundle / "Contents" / "MacOS" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    for tool in ("ffmpeg", "ffprobe"):
        target = tools / tool
        shutil.copy2(ROOT / "tools" / tool, target)
        target.chmod(0o755)

    bundler = shutil.which("dylibbundler")
    if bundler is None:
        print(
            "dylibbundler not found (brew install dylibbundler) — "
            "the bundled FFmpeg may still reference Homebrew libraries."
        )
        return

    lib_dir = tools / "lib"
    for tool in ("ffmpeg", "ffprobe"):
        binary = tools / tool
        result = subprocess.run(
            [
                bundler,
                "-of",
                "-b",
                "-x",
                str(binary),
                "-d",
                str(lib_dir),
                "-p",
                "@executable_path/lib",
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"dylibbundler failed for {tool}: {result.stderr.strip()[-400:]}")

    # Rewritten binaries and copied dylibs need a fresh ad-hoc signature.
    for path in [*(tools.glob("*")), *(lib_dir.glob("*.dylib") if lib_dir.is_dir() else [])]:
        if path.is_file():
            subprocess.run(
                ["codesign", "--force", "--sign", "-", str(path)],
                capture_output=True,
                text=True,
            )


# ----------------------------------------------------------------- Linux
def package_linux(png: Path | None) -> list[Path]:
    app_folder = DIST / APP_NAME
    if not (app_folder / APP_NAME).is_file():
        raise SystemExit(f"Expected executable was not created: {app_folder / APP_NAME}")
    _bundle_tools(app_folder)
    _bundle_licenses(app_folder)

    created: list[Path] = []
    archive = ROOT / "LinkToClip-linux-x86_64.tar.gz"
    print(f"Creating {archive.name}…")
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(app_folder, arcname=APP_NAME)
    print(f"  {archive.name} ({archive.stat().st_size / 1024 / 1024:.1f} MB)")
    created.append(archive)

    deb = _package_deb(app_folder, png)
    if deb:
        created.append(deb)
    if "--skip-appimage" not in sys.argv:
        appimage = _package_appimage(app_folder, png)
        if appimage:
            created.append(appimage)
    return created


def _package_deb(app_folder: Path, png: Path | None) -> Path | None:
    if shutil.which("dpkg-deb") is None:
        print("dpkg-deb not found — skipping the .deb package.")
        return None

    stage = ROOT / "build" / "deb"
    if stage.is_dir():
        shutil.rmtree(stage)
    lib_dir = stage / "usr" / "lib" / "linktoclip"
    bin_dir = stage / "usr" / "bin"
    apps_dir = stage / "usr" / "share" / "applications"
    icon_dir = stage / "usr" / "share" / "icons" / "hicolor" / "256x256" / "apps"
    control_dir = stage / "DEBIAN"
    for directory in (lib_dir, bin_dir, apps_dir, icon_dir, control_dir):
        directory.mkdir(parents=True, exist_ok=True)

    shutil.copytree(app_folder, lib_dir, dirs_exist_ok=True)
    (bin_dir / "linktoclip").symlink_to("../lib/linktoclip/LinkToClip")
    (apps_dir / "linktoclip.desktop").write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=LinkToClip\n"
        "Comment=Arabic RTL downloader for public media links\n"
        "Exec=/usr/lib/linktoclip/LinkToClip %U\n"
        "Icon=linktoclip\n"
        "Terminal=false\n"
        "Categories=AudioVideo;Network;\n",
        encoding="utf-8",
    )
    if png is not None and png.is_file():
        shutil.copy2(png, icon_dir / "linktoclip.png")

    installed_size = sum(p.stat().st_size for p in lib_dir.rglob("*") if p.is_file()) // 1024
    (control_dir / "control").write_text(
        "Package: linktoclip\n"
        f"Version: {VERSION}\n"
        "Section: video\n"
        "Priority: optional\n"
        "Architecture: amd64\n"
        "Depends: libc6, libxkbcommon0, libegl1, libgl1, libdbus-1-3, libxcb-cursor0\n"
        f"Installed-Size: {installed_size}\n"
        "Maintainer: LinkToClip contributors\n"
        "Description: Arabic RTL downloader for public media links\n"
        " Desktop and mobile downloader for YouTube, Facebook, Instagram, TikTok,\n"
        " SoundCloud and X. Public content only.\n",
        encoding="utf-8",
    )

    target = ROOT / "LinkToClip-linux-amd64.deb"
    result = subprocess.run(
        ["dpkg-deb", "--build", "--root-owner-group", str(stage), str(target)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"dpkg-deb failed: {result.stderr.strip()}")
        return None
    print(f"  {target.name} ({target.stat().st_size / 1024 / 1024:.1f} MB)")
    return target


def _package_appimage(app_folder: Path, png: Path | None) -> Path | None:
    tools_dir = ROOT / "build" / "appimage"
    tool = tools_dir / "appimagetool-x86_64.AppImage"
    tools_dir.mkdir(parents=True, exist_ok=True)
    try:
        if not tool.is_file():
            print("Downloading appimagetool…")
            urllib.request.urlretrieve(APPIMAGE_TOOL_URL, tool)
            tool.chmod(0o755)

        appdir = ROOT / "build" / "LinkToClip.AppDir"
        if appdir.is_dir():
            shutil.rmtree(appdir)
        shutil.copytree(app_folder, appdir / "usr" / "bin" / APP_NAME, dirs_exist_ok=True)
        (appdir / "AppRun").symlink_to(f"usr/bin/{APP_NAME}/{APP_NAME}")
        (appdir / "linktoclip.desktop").write_text(
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=LinkToClip\n"
            "Exec=LinkToClip\n"
            "Icon=linktoclip\n"
            "Terminal=false\n"
            "Categories=AudioVideo;Network;\n",
            encoding="utf-8",
        )
        if png is not None and png.is_file():
            shutil.copy2(png, appdir / "linktoclip.png")

        target = ROOT / "LinkToClip-linux-x86_64.AppImage"
        env = dict(os.environ, ARCH="x86_64")
        result = subprocess.run(
            [str(tool), "--appimage-extract-and-run", str(appdir), str(target)],
            capture_output=True,
            text=True,
            env=env,
        )
        if result.returncode != 0:
            print(f"appimagetool failed: {result.stderr.strip()[-500:]}")
            return None
        target.chmod(0o755)
        print(f"  {target.name} ({target.stat().st_size / 1024 / 1024:.1f} MB)")
        return target
    except Exception as exc:  # noqa: BLE001 - AppImage is best effort only
        print(f"AppImage build skipped: {exc}")
        return None


# ----------------------------------------------------------------- macOS
def package_macos(icns: Path | None) -> list[Path]:
    bundle = DIST / f"{APP_NAME}.app"
    if not bundle.is_dir():
        raise SystemExit(f"Expected application bundle was not created: {bundle}")
    _bundle_tools_macos(bundle)
    _bundle_licenses(bundle / "Contents" / "Resources")

    # Ad-hoc signature: enough for local use and for Homebrew-style distribution.
    if shutil.which("codesign"):
        subprocess.run(
            ["codesign", "--deep", "--force", "--sign", "-", str(bundle)],
            capture_output=True,
            text=True,
        )

    archive = ROOT / f"LinkToClip-macos-{ARCH}.zip"
    print(f"Creating {archive.name}…")
    subprocess.run(
        ["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(bundle), str(archive)],
        check=True,
    )
    print(f"  {archive.name} ({archive.stat().st_size / 1024 / 1024:.1f} MB)")
    return [archive]


def _check_artifacts(created: list[Path], expected: list[str], strict: bool) -> int:
    names = {path.name for path in created if path.is_file()}
    missing = [name for name in expected if name not in names]
    if not missing:
        return 0
    message = "Missing build artifacts: " + ", ".join(missing)
    print(message, file=sys.stderr)
    return 1 if strict else 0


def main() -> int:
    strict = "--strict" in sys.argv
    check_inputs()
    png, icns = generate_icons()
    icon = icns if sys.platform == "darwin" else png
    run_pyinstaller(icon)
    if sys.platform == "darwin":
        created = package_macos(icns)
        code = _check_artifacts(
            created,
            [f"LinkToClip-macos-{ARCH}.zip"],
            strict,
        )
    elif sys.platform.startswith("linux"):
        created = package_linux(png)
        expected = [
            "LinkToClip-linux-x86_64.tar.gz",
            "LinkToClip-linux-amd64.deb",
            "LinkToClip-linux-x86_64.AppImage",
        ]
        if "--skip-appimage" in sys.argv:
            expected.remove("LinkToClip-linux-x86_64.AppImage")
        code = _check_artifacts(created, expected, strict)
    else:
        raise SystemExit("This script builds Linux and macOS. Use build_portable.py on Windows.")
    print("\nBuild complete.")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
