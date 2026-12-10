# المعمارية

## المبدأ

منصة واحدة = تطبيق واحد بتقنيته المناسبة. المستودع الموحّد بيجمعهم في مكان واحد،
لكن **مفيش محاولة لتوحيد واجهة المستخدم أو لغة البرمجة** بينهم.
التوحيد في **المكان + رقم الإصدار + الـ CI** فقط.

| الطبقة | أندرويد | سطح المكتب | الويب | آيفون |
| --- | --- | --- | --- | --- |
| الواجهة | Kotlin + Compose | Python + PySide6 (QSS) | HTML/CSS/JS خام (RTL) | SwiftUI + PWA |
| التنزيل | yt-dlp مُضمّن + NewPipeExtractor | yt-dlp + FFmpeg | **عبر `services/api`** | **عبر `services/api`** |
| التخزين المحلي | Room + DataStore | JSON في `%APPDATA%` / `~/Library/Application Support` / `~/.local/share` | localStorage (سجل + تفضيلات) | UserDefaults |
| التحديثات | GitHub Releases API | GitHub Releases API | تلقائي (ويب) | App Store / TestFlight |

## ليه الويب محتاج سيرفر؟

المتصفح **مش** يقدر يشغّل yt-dlp أو FFmpeg، والمنصات بتمنع الطلبات من نطاق تالت (CORS).
فالويب وآيفون بيعتمدوا على `services/api`:

```
[apps/web] ──POST /api/analyze──▶ [services/api]
                                    ├── apps/desktop/src/app/extraction/*  (منطق لكل منصة)
                                    ├── apps/desktop/src/app/core/*        (خيارات yt-dlp والصيغ)
                                    ├── yt-dlp + ffmpeg (داخل Docker)
                                    └── طابور مهام + تخزين مؤقت

[apps/web] ◀─poll /api/jobs/{id}─   التقدم والحالة
[apps/web] ──GET /api/jobs/{id}/file─▶ الملف الناتج (يُحذف بعد مهلة)
```

الاستفادة الأساسية: كود سطح المكتب **أصلاً** مقسّم provider لكل منصة
(`youtube.py`, `facebook.py`, …) + `format_logic.py` + `ytdlp_options.py`.
السيرفر بيلفّهم في endpoints — مش بيعيد كتابتهم.

`ltc_api/paths.py` بيسجّل `app.core` كـ namespace module قبل أي import،
عشان `format_logic` يتقرأ من غير تحميل PySide6 (اللي `app/core/__init__.py`
بيستورده). أي تعديل في الـ API لازم يعدي من هنا.

### متطلبات إجبارية للسيرفر

- حد أقصى للتنزيلات المتزامنة + طابور (`LTC_MAX_CONCURRENT`, `LTC_MAX_QUEUE`).
- Rate limit بالـ IP وحجم أقصى للملف (`LTC_RATE_ANALYZE`, `LTC_MAX_FILESIZE`).
- مهمة تنظيف دورية للملفات المؤقتة (`LTC_JOB_TTL`).
- صفر تخزين دائم — الملف بيتشال بعد انتهاء المهلة.

## سطح المكتب متعدد المنصات

نفس الكود بينبني على ويندوز ولينكس وماك. الفروق كلها محصورة في شوية ملفات:

- `src/app/paths.py`: مجلدات البيانات (`%APPDATA%` / `~/Library/Application Support`
  / `XDG_DATA_HOME`) والبحث عن FFmpeg (PATH، أو `tools/` جوه الحزمة).
- `src/app/ui/theme.py`: الوضع الفاتح/الغامق (`defaults` على ماك، `gsettings` على لينكس).
- `src/app/ui/icons.py`: أيقونة PNG خارج ويندوز بدل ICO.
- `build/build_portable.py` (ويندوز) و`build/build_unix.py` (لينكس + ماك).

كل تعديل لازم يكون محاط بشرط منصة، فسلوك ويندوز يفضل **زي ما هو حرفيًا**.

## لينكس وماك

- **لينكس:** `build_unix.py` بيطلع `AppImage` + `.deb` + `.tar.gz`، وFFmpeg
  بينزل static جوه الحزمة فمش محتاج تثبيت أي حاجة على جهاز المستخدم.
- **ماك:** `.app` + `LinkToClip-macos-<arch>.zip` (نسختين: Apple Silicon وIntel)،
  FFmpeg بيتجمّع بـ `dylibbundler` والتوقيع ad-hoc. للتوزيع العام بدون تحذير
  Gatekeeper محتاج Apple Developer ID + notarization.

## آيفون

1. **PWA (المتاح دلوقتي)** — نفس `apps/web` مع manifest + service worker →
   Safari ← «إضافة إلى الشاشة الرئيسية». التنزيل بيروح لتطبيق Files.
   صفر تكلفة، ومفيش مراجعة App Store.
2. **SwiftUI (`apps/ios`)** — عميل كامل على نفس الـ API (تحليل، اختيار جودة،
   قوائم تشغيل، تقدم، تحميل). جاهز للفتح في Xcode وبناء Archive.
   لازم Mac + حساب Apple. مفيش yt-dlp محلي على iOS (مفيش Python runtime مسموح)
   → السيرفر إجباري.

## اللي مش مستخدم

- **Flutter / Kotlin Multiplatform**: معناه إعادة كتابة تطبيق الأندرويد الشغال.
- **Electron / Tauri**: تطبيق سطح المكتب شغال بـ PySide6 ومحقق — مفيش سبب نستبدله.
- **React/Vite للويب**: مفيش Node على أجهزة البناء، والموقع مش محتاج bundler —
  HTML/CSS/JS خام أسرع وأبسط للنشر على أي استضافة ساكنة.
- **yt-dlp في المتصفح (WASM)**: مش عملي (حجم، شبكة، ffmpeg).
