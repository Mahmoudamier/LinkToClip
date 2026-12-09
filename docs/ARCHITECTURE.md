# المعمارية

## المبدأ

منصة واحدة = تطبيق واحد بتقنيته المناسبة. المستودع الموحّد بيجمعهم في مكان واحد،
لكن **مفيش محاولة لتوحيد واجهة المستخدم أو لغة البرمجة** بينهم.

| الطبقة | أندرويد | سطح المكتب | ويب | آيفون |
| --- | --- | --- | --- | --- |
| الواجهة | Kotlin + Compose | Python + PySide6 (QSS) | React + Vite (RTL) | SwiftUI / PWA |
| التنزيل | yt-dlp مُضمّن + NewPipeExtractor | yt-dlp + FFmpeg | **عبر `services/api`** | **عبر `services/api`** |
| التخزين المحلي | Room + DataStore | JSON في `%APPDATA%` / `~/.local/share` | IndexedDB (تفضيلات فقط) | UserDefaults |
| التحديثات | GitHub Releases API | GitHub Releases API | تلقائي (ويب) | TestFlight |

## ليه الويب محتاج سيرفر؟

المتصفح **مش** يقدر يشغّل yt-dlp أو FFmpeg، والمنصات بتمنع الطلبات من نطاق تالت (CORS).
فالويب وآيفون بيعتمدوا على `services/api`:

```
[apps/web] ──POST /analyze──▶ [services/api]
                              ├── apps/desktop/src/app/extraction/*  (منطق لكل منصة)
                              ├── apps/desktop/src/app/core/*        (خيارات yt-dlp والصيغ)
                              ├── yt-dlp + ffmpeg (داخل Docker)
                              └── تخزين مؤقت + طابور مهام

[apps/web] ◀──SSE /progress──   حالة التحميل لحظيًا
[apps/web] ──GET /file/{token}─▶ ملف موقّع مؤقت (يُحذف تلقائيًا)
```

الاستفادة الأساسية: كود سطح المكتب **أصلاً** مقسّم provider لكل منصة
(`youtube.py`, `facebook.py`, …) + `format_logic.py` + `ytdlp_options.py`.
السيرفر بيلفّهم في endpoints — مش بيعيد كتابتهم.

### متطلبات إجبارية للسيرفر

- حد أقصى للتنزيلات المتزامنة + طابور.
- Rate limit بالـ IP (مثلاً 10 تحليل/دقيقة) وحجم أقصى للملف.
- روابط تحميل موقّعة بمدة صلاحية قصيرة.
- مهمة تنظيف دورية للملفات المؤقتة (مثلاً بعد ساعة).
- صفر تخزين دائم — الملف بيتشال بعد التحميل.

## لينكس

تطبيق `apps/desktop` هو نفسه بينبني على لينكس. النقطة الوحيدة إن
`src/app/paths.py` بيقرأ `APPDATA` / `USERPROFILE` ويدور على `ffmpeg.exe`.

**بدون أي تعديل كود** ينفع بتشغيل بـ wrapper:

```sh
#!/usr/bin/env bash
DIR="$(cd "$(dirname "$0")" && pwd)"
export APPDATA="${XDG_DATA_HOME:-$HOME/.local/share}/AppData"
export USERPROFILE="$HOME"
exec "$DIR/LinkToClip" "$@"
```

(عشان `default_download_dir()` تطلع `~/Downloads/LinkToClip`، و ffmpeg بيتلقّى من
`shutil.which` الموجود أصلاً.)

بعد التأكد، التحسين المطلوب للتوزيع: `sys.platform` في `paths.py` +
`build/build_linux.py` + AppImage/.deb. أي تعديل لازم يكون محاط بشرط منصة
فسلوك ويندوز يفضل زي ما هو.

## آيفون

1. **PWA** — نفس `apps/web` مع manifest + service worker → «إضافة إلى الشاشة الرئيسية».
   التنزيل بيروح لتطبيق Files. صفر تكلفة، ومفيش مراجعة App Store.
2. **SwiftUI** — عميل على نفس الـ API + Share Extension. لازم Mac + حساب Apple.
   مفيش yt-dlp محلي على iOS (مفيش Python runtime مسموح) → السيرفر إجباري.

## اللي مش مستخدم

- **Flutter / Kotlin Multiplatform**: معناه إعادة كتابة تطبيق الأندرويد الشغال.
- **Electron / Tauri**: تطبيق سطح المكتب شغال بـ PySide6 ومحقق — مفيش سبب نستبدله.
- **yt-dlp في المتصفح (WASM)**: مش عملي (حجم، شبكة، ffmpeg).
