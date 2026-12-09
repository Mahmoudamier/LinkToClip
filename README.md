# LinkToClip (Windows) 🪟

> 📱 **لإصدار الأندرويد:** [Mahmoudamier/LinkToClip](https://github.com/Mahmoudamier/LinkToClip)  
> 🪟 **هذا المستودع لإصدار الويندوز فقط — LinkToClip (Windows).**

A small, fast **Windows** desktop app for downloading **publicly accessible** media from the platforms you already use.

> **Paste a link → choose Audio or Video → choose Quality → Download.**
> **الصق الرابط ← اختر صوت أو فيديو ← اختر الجودة ← ابدأ التحميل.**

No account, no complicated settings, no media library — just one clear flow.
لا يحتاج تسجيل دخول ولا إعدادات معقدة — مجرد خطوة واحدة واضحة.

---

## What it does

- Detects the platform automatically from the pasted URL and shows a small badge.
- Analyses the link and shows the real title, thumbnail, duration and the **actual formats the platform offers**.
- Offers only the options that genuinely exist:
  - **Video:** 144p → 2160p 4K, depending on the source, with estimated file sizes.
  - **Audio:** real bitrates from the source (e.g. 96, 128, 192 kbps), kept in their original audio stream when possible.
- Downloads in the background with progress, speed, size and ETA. Pause/resume and cancel are supported.
- Produces **editor-friendly video files**: H.264 video + AAC audio inside MP4, so they open with sound in Premiere, After Effects, DaVinci Resolve and CapCut. If a platform only offers VP9/AV1 or Opus, the app rewrites the finished file automatically.
- Has a **check-for-updates** button in Settings: it asks GitHub for the latest release and offers the download link when a newer version exists.
- Handles playlists as a simple list: choose the whole playlist or only selected items, pick one quality, and every item lands in a folder named after the playlist.
- Keeps download history between sessions and stores settings in your Windows user profile (not next to the app).
- Works offline for the interface; internet is only needed for analysis and downloads.

### Supported platforms

| Platform | Individual media | Playlists | Notes |
|---|---|---|---|
| YouTube | ✔ video + audio | ✔ playlists | Videos, Shorts, live URLs, playlist links |
| Facebook | ✔ video | — | Public videos, reels and `fb.watch` links |
| Instagram | ✔ video/reels | — | Public posts and reels |
| TikTok | ✔ video | — | Public videos, `vm.tiktok.com` / `vt.tiktok.com` links |
| SoundCloud | ✔ audio tracks | ✔ sets/playlists | Public tracks only — audio-only by design |

The portable build bundles `curl_cffi` so yt-dlp can make the browser-like public
requests TikTok requires. No login cookies or private-content bypass is used.

---

## Get the portable version (recommended)

1. Download **`LinkToClip_Windows_Portable.zip`** from the latest release:  
   👉 https://github.com/Mahmoudamier/LinkToClip_Windows/releases/latest
2. Extract it anywhere — a folder on your desktop, a USB drive, `C:\Apps`, etc.
3. Double-click **`LinkToClip_Windows.exe`**.

> لا تحتاج تثبيت Python أو أي برامج إضافية — كل شيء مضمّن داخل الملف، ويعمل على Windows 10/11 (64-bit).

There is nothing to install. Python, Qt and FFmpeg are all included. The folder can be moved or copied to another Windows 10/11 (64-bit) computer and will still work.

### Portable folder layout

```
LinkToClip_Windows/
├── LinkToClip_Windows.exe      ← double-click this
├── _internal/                  ← Python runtime, Qt libraries, plugins
├── tools/
│   ├── ffmpeg.exe
│   └── ffprobe.exe
├── assets/
│   ├── logo.png                 ← transparent identity (window/taskbar)
│   ├── logo_transparent.png     ← transparent cutout
│   └── app.ico                  ← transparent Windows icon
├── README.md
├── LICENSE
├── THIRD_PARTY_NOTICES.md
├── FFMPEG_LICENSE.txt
└── VERSION
```

User data (settings, history, logs) is stored in:
```
%APPDATA%\LinkToClip_Windows\
```
Downloaded files go to `%USERPROFILE%\Downloads\LinkToClip` by default and can be changed in **Settings**.

---

## How to use

1. Open the app. If a supported link is on your clipboard, a small **Paste** hint appears — click it or paste manually.
2. Click **Analyze**. The app identifies the platform and loads real metadata and formats.
3. Choose **Video** or **Audio** (unavailable options are hidden, not shown as disabled).
4. Choose a quality. The highest genuinely available quality is marked **BEST**; estimated size is shown when the platform provides it.
5. Click **Download**.
6. Watch progress in *Home*, or open the **Downloads** page to manage several downloads at once.

For playlists: tick the items you want (or Select all / Deselect all), pick one quality and press Download. Items are saved into a subfolder named after the playlist.

### Download actions

- **Open file** / **Open containing folder** after completion.
- **Pause / Resume** while running. Resume continues the partial file when the server supports HTTP range requests.
- **Cancel** at any time; cancelled downloads can be retried from the Downloads page.
- **Retry** failed or interrupted downloads.
- **Remove** an entry from history (the downloaded file is not deleted).

---

## Build from source

Requirements: Windows 10/11 64-bit, Python 3.12+, internet access for the first build.

```bat
cd LinkToClip_Windows
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt

REM 1. Download FFmpeg/FFprobe into tools\ (one time only)
py -3.12 build\fetch_tools.py

REM 2. Run the app from source
py -3.12 src\main.py

REM 3. Build the portable ZIP (PyInstaller One-Folder)
py -3.12 build\build_portable.py
```

The build produces:

- `dist\LinkToClip_Windows\LinkToClip_Windows.exe`
- `LinkToClip_Windows_Portable.zip`

To test the build from source:

```bat
py -3.12 -m unittest discover -s tests -v
```

For a visual check of the UI without packaging, run `run_dev.bat`.

### Optional installer

`build\installer.iss` is an optional [Inno Setup 6](https://jrsoftware.org/isinfo.php) script that wraps the portable folder in a classic installer. The portable ZIP is the primary deliverable; the installer is provided for convenience.

---

## Architecture

```
src/
├── main.py                     entry point
└── app/
    ├── constants.py            app metadata and status values
    ├── paths.py                portable path resolution (%APPDATA%, bundled tools)
    ├── detection.py            local URL platform detection + normalisation
    ├── models.py               shared dataclasses
    ├── settings.py             persistent settings (JSON)
    ├── history.py              persistent download history (JSON)
    ├── logging_setup.py        rotating log file + yt-dlp log adapter
    ├── extraction/             one provider per platform
    │   ├── base.py
    │   ├── registry.py
    │   ├── youtube.py
    │   ├── facebook.py
    │   ├── instagram.py
    │   ├── tiktok.py
    │   └── soundcloud.py
    ├── core/
    │   ├── ytdlp_options.py    shared yt-dlp configuration
    │   ├── format_logic.py     real quality options, sizes, sorting
    │   ├── extractor.py        async analysis service
    │   └── downloader.py       queue, progress, pause/resume, playlists
    └── ui/
        ├── theme.py            light/dark/system palettes and stylesheet
        ├── icons.py            vector icons drawn with QPainter
        ├── widgets.py          thumbnails, quality rows, progress panel
        ├── home_view.py        main flow
        ├── downloads_view.py   history and live progress
        ├── settings_view.py    minimal settings
        └── main_window.py      wiring
```

Each platform has its own provider for URL validation, capability flags and human-readable error hints. All extraction and downloading goes through yt-dlp; FFmpeg is only used for merging separate video/audio streams or extracting audio from a video. The GUI never touches the network directly (except loading thumbnails asynchronously).

---

## Technical notes and limitations

- **Public content only.** Private, members-only, DRM-protected, login-gated, paywalled or region-blocked media is not supported. The app never attempts to bypass access controls. If a platform blocks a request, the real error is shown with a plain-language hint.
- **No invented qualities or fake success.** Every option comes from yt-dlp's format list, and completion is only reported after the output file is verified on disk.
- **Quality on playlists** is derived from the first item; for other items yt-dlp picks the same height/bitrate where available and the closest supported stream otherwise.
- **Pause/resume** happens between download chunks. Resuming a cancelled download depends on the server supporting HTTP range requests and on the partial file still being present.
- **File size** is shown only when the platform provides it or when a reliable estimate can be calculated from bitrate and duration.
- **Instagram/Facebook/TikTok** frequently change their public endpoints. If a platform starts failing, update the pinned `yt-dlp` and `curl_cffi` versions in `requirements.txt`, reinstall, and rebuild.
- **Restoring active downloads:** downloads interrupted by an app restart are marked as failed in history; press **Retry** to continue from the partial file.
- **Optional private content:** advanced users may place their own Netscape-format `cookies.txt` in `%APPDATA%\LinkToClip_Windows\cookies.txt` to access content their own account is entitled to. This file is never bundled or uploaded.
- FFmpeg and FFprobe are redistributed under the GPL; see `THIRD_PARTY_NOTICES.md`.

---

## Publishing to GitHub Releases

1. Update `VERSION` and `src/app/constants.py` (`APP_VERSION`), then rebuild.
2. Verify the executable launches from a folder with no Python installed.
3. Upload `LinkToClip_Windows_Portable.zip` as a release asset and write release notes.
4. Never commit `tools/*.exe`, `.venv`, `dist/`, `build/` or `*.zip` (see `.gitignore`).

---

## License

LinkToClip_Windows source code is licensed under the MIT License — see `LICENSE`.
Third-party components keep their own licenses — see `THIRD_PARTY_NOTICES.md`.
