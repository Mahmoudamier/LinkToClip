# LinkToClip

تطبيق عربي (RTL) لتنزيل الوسائط العامة من يوتيوب وساوندكلاود وفيسبوك وإنستغرام وتيك توك وإكس (تويتر) — **مستودع واحد لكل المنصات**.

> الصق الرابط ← اختر صوت أو فيديو ← اختر الجودة ← ابدأ التحميل.

## اختار جهازك

| جهازك | الملف | التثبيت في 30 ثانية |
| --- | --- | --- |
| 🤖 **أندرويد 8.0+** | [`LinkToClip.apk`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip.apk) | نزّل الملف ← افتحه ← اسمح بـ«تثبيت من هذا المصدر» ← تثبيت |
| 🪟 **ويندوز 10/11** | [`LinkToClip_Windows_Portable.zip`](https://github.com/Mahmoudamier/LinkToClip_Windows/releases/latest/download/LinkToClip_Windows_Portable.zip) | فك ضغط الملف ← افتح `LinkToClip_Windows.exe` (لو ظهر تحذير SmartScreen: More info ← Run anyway) |
| 🍎 **ماك Apple Silicon** (M1 فأحدث) | [`LinkToClip-macos-arm64.zip`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip-macos-arm64.zip) | فك الضغط ← اسحب `LinkToClip.app` لمجلد Applications ← أول مرة كليك يمين ← Open |
| 🍎 **ماك Intel** (أجهزة أقدم) | [`LinkToClip-macos-x86_64.zip`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip-macos-x86_64.zip) | نفس الخطوات. مش متأكد من المعالج؟ Apple ← **About This Mac** |
| 🐧 **لينكس** | [`AppImage`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip-linux-x86_64.AppImage) · [`.deb`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip-linux-amd64.deb) · [`.tar.gz`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip-linux-x86_64.tar.gz) | AppImage: كليك يمين ← Properties ← Allow executing ← Open. أو: `sudo apt install ./LinkToClip-linux-amd64.deb` |
| 🍏 **آيفون / آيباد** | **الموقع نفسه** | من **Safari**: افتح الموقع ← زر المشاركة ← **إضافة إلى الشاشة الرئيسية** — هيشتغل كتطبيق بملء الشاشة |
| 🌐 **من أي متصفح** | **الموقع** | افتح الموقع على الكمبيوتر والموبايل — مفيش تثبيت. التحليل والتنزيل على الخادم |

> **مش لاقي جهازك؟** افتح الموقع من المتصفح: هو بيقرأ نوع جهازك ويرتّب
> البطاقة المناسبة لك أول القائمة ويشرح خطوات التثبيت تلقائيًا.

## بنية المستودع

```
apps/
├── android/      تطبيق أندرويد — Kotlin + Jetpack Compose + Room + WorkManager
├── desktop/      تطبيق سطح المكتب — Python 3.12 + PySide6 + yt-dlp (ويندوز / لينكس / ماك)
├── web/          الموقع — HTML/CSS/JS خام + PWA (مفيش خطوة بناء)
└── ios/          تطبيق آيفون — SwiftUI (Xcode) + PWA جاهزة فورًا

services/
└── api/          خدمة التحليل والتنزيل للويب وآيفون — FastAPI + yt-dlp + ffmpeg

docs/             المعمارية وقواعد الإصدارات
.github/workflows/ CI/CD لكل منصة
```

كل تطبيق بيحتفظ بأداة البناء بتاعته (Gradle / pip / بدون بناء). التوحيد في
**المكان + الإصدار + الـ CI** فقط — مش في نظام البناء.

## التطوير السريع

```bash
# أندرويد (محتاج Android SDK + JDK 17)
cd apps/android && ./gradlew assembleDebug
# أو افتح فولدر apps/android في Android Studio

# سطح المكتب
cd apps/desktop
python -m venv .venv
# Windows: .venv\Scripts\activate    |    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python build/fetch_tools.py
python src/main.py

# الموقع + الـ API
cd services/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn ltc_api.main:app --port 8787      # الموقع على http://localhost:8787
```

الأوامر المختصرة في `Taskfile.yml` (محتاج [Task](https://taskfile.dev)):

```bash
task android:build     # APK
task desktop:run       # تشغيل من المصدر
task desktop:build     # حزمة بورتاج (ويندوز)
task test              # اختبارات الوحدة لكل التطبيقات المتاحة
```

تفاصيل النشر: [`apps/web/README.md`](apps/web/README.md) (الموقع)،
[`services/api/README.md`](services/api/README.md) (الخادم)،
[`apps/ios/README.md`](apps/ios/README.md) (آيفون).

## ⚠️ قاعدة الإصدارات (مهمة)

زر «التحقق من التحديثات» في التطبيقات بيقرأ `releases/latest` من جيت هب:

- **أندرويد** ← `Mahmoudamier/LinkToClip` → لازم **كل Release** فيه أصل اسمه `LinkToClip.apk`، والتاج يساوي `versionName`.
- **ويندوز** ← `Mahmoudamier/LinkToClip_Windows` → لازم يكون فيه `LinkToClip_Windows_Portable.zip`.

عشان كده كل منصات `LinkToClip` (أندرويد + لينكس + ماك) بتتنشر في **نفس الـ Release ونفس التاج**
من خلال `.github/workflows/release.yml`. لو نشرت إصدار من غير `LinkToClip.apk`، كل مستخدمي
الأندرويد هيشوفوا «فيه تحديث» والتحميل هيرجع 404. التفاصيل في [`docs/RELEASING.md`](docs/RELEASING.md).

## الترخيص

كل تطبيق بيحتفظ بترخيصه داخل فولدره — راجع `apps/*/LICENSE`. الكود متاح للاستخدام الشخصي والتعلّم.
