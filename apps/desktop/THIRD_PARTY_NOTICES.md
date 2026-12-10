# Third-party notices

LinkToClip_Windows includes the following third-party software. Each component remains
under its own licence. Full licence texts are available at the URLs below and in the
source archives of the respective projects.

| Component | Version | Licence | Project |
|---|---|---|---|
| PySide6 (Qt for Python) | 6.9.1 | LGPLv3 / GPLv3 / commercial | https://www.qt.io/licensing/ |
| yt-dlp | 2026.10.26 | Unlicense (public domain) | https://github.com/yt-dlp/yt-dlp |
| curl_cffi | 0.17.0 | MIT | https://github.com/lexiforest/curl_cffi |
| cffi | 2.1.1 | MIT | https://cffi.readthedocs.io/ |
| pycparser | 3.12 | BSD-3-Clause | https://github.com/eliben/pycparser |
| FFmpeg / FFprobe (gyan.dev essentials) | 9.1 (win64) | GPLv3 | https://www.gyan.dev/ffmpeg/builds/ · https://ffmpeg.org/legal.html |
| PyInstaller | 6.14.2 | GPLv2 with exception | https://pyinstaller.org/en/stable/license.html |
| Pillow (build-time only) | 11.x | HPND | https://python-pillow.org/ |
| requests (build-time only) | 2.x | Apache-2.0 | https://requests.readthedocs.io/ |
| Tajawal Arabic font (bundled) | Google Fonts | SIL Open Font License 1.1 | https://github.com/google/fonts/tree/main/ofl/tajawal |

## FFmpeg GPL note

The bundled `tools/ffmpeg.exe` and `tools/ffprobe.exe` are GPL-licensed official
Windows builds from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/). The full GPLv3
text is shipped as `FFMPEG_LICENSE.txt`. They are redistributed because the app needs
them for stream merging and audio extraction. Corresponding source code is available
from https://ffmpeg.org/download.html and the build page listed above.

If you require LGPL-only binaries, replace the two executables in `tools/` with an
LGPL build and rebuild the portable ZIP.

## Bundled font

The Arabic typeface Tajawal is bundled under `assets/fonts/` and licensed under the
SIL Open Font License 1.1. The full licence text is shipped as `assets/fonts/OFL.txt`.

No third-party licence is removed or overridden by the MIT licence of LinkToClip_Windows.
