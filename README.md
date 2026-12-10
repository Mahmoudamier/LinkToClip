# LinkToClip

تطبيق عربي (RTL) لتنزيل الوسائط العامة من يوتيوب وساوندكلاود وفيسبوك وإنستغرام وتيك توك وإكس (تويتر) — **مستودع واحد لكل المنصات، وصفحة تحميل واحدة لكل الأجهزة**.

> الصق الرابط ← اختر صوت أو فيديو ← اختر الجودة ← ابدأ التحميل.

## 🚀 رابط واحد لكل الأجهزة

**[mahmoudamier.github.io/LinkToClip](https://mahmoudamier.github.io/LinkToClip/)** — افتح اللينك وخلاص:
الصفحة بتقرأ نوع جهازك (أندرويد / ويندوز / ماك / لينكس) وتبدأ تحميل الملف الصح
**من آخر إصدار تلقائيًا**. مفيش حساب، مفيش تثبيت، ومفيش لف ودوران.

## ⬇️ نزّل التطبيق

**اختار جهازك من الجدول واضغط على اسم الملف.** كل الملفات موجودة في صفحة واحدة:
[**أحدث إصدار ← Releases**](https://github.com/Mahmoudamier/LinkToClip/releases/latest)

### 📱 موبايل

| # | جهازك | الملف | التثبيت في 30 ثانية |
|:-:|-------|-------|---------------------|
| 1 | **أندرويد 8.0+** | [`LinkToClip.apk`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip.apk) | نزّل الملف ← افتحه ← اسمح بـ«تثبيت من هذا المصدر» ← تثبيت. بعد كده بيتحدّث من نفسه |
| 2 | **آيفون / آيباد** | [`apps/ios`](apps/ios/README.md) (من المصدر) | التطبيق جاهز في الكود، لكنه محتاج **خادم `services/api` شغّال + Mac + Xcode** للبناء — مفيش ملف جاهز للتحميل على جيت هب |

### 💻 كمبيوتر

| # | جهازك | الملف | التثبيت في 30 ثانية |
|:-:|-------|-------|---------------------|
| 3 | **ويندوز 10/11** | [`LinkToClip_Windows_Portable.zip`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip_Windows_Portable.zip) | فك ضغط الملف ← شغّل `LinkToClip_Windows.exe` ← لو ظهر تحذير SmartScreen: **More info** ← **Run anyway** |
| 4 | **ماك Apple Silicon** (M1 فأحدث) | [`LinkToClip-macos-arm64.zip`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip-macos-arm64.zip) | فك الضغط ← اسحب `LinkToClip.app` لمجلد Applications ← أول مرة: كليك يمين ← **Open** |
| 5 | **ماك Intel** (أجهزة أقدم) | [`LinkToClip-macos-x86_64.zip`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip-macos-x86_64.zip) | نفس خطوات نسخة Apple Silicon. **مش متأكد من المعالج؟** Apple ← **About This Mac** |
| 6 | **لينكس x86_64** | [`AppImage`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip-linux-x86_64.AppImage) · [`.deb`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip-linux-amd64.deb) · [`.tar.gz`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip-linux-x86_64.tar.gz) | AppImage: كليك يمين ← Properties ← **Allow executing** ← Open. أو: `sudo apt install ./LinkToClip-linux-amd64.deb` |

> **صفحة الإصدار** بتعرض الملفات في قسم **Assets** بالترتيب الأبجدي، مش حسب الجهاز —
> الجدول فوق هو المرجع، وكل رابط فيه بيحمّل الملف الصح على طول. وفي كل إصدار ملف
> `SHA256SUMS.txt` للتحقق من سلامة الملفات.

> **أسماء الملفات:** `apk` = أندرويد · `Windows_Portable.zip` = ويندوز · `macos-arm64` = ماك حديث ·
> `macos-x86_64` = ماك قديم · `linux-…AppImage` = لينكس.

**التحديثات:** أندرويد بيتحدّث من نفسه من هذا المستودع، وويندوز بيتحدّث من نفسه من
[`LinkToClip_Windows`](https://github.com/Mahmoudamier/LinkToClip_Windows) (نفس ملف الـ ZIP بينشر في الاتنين).

## بنية المستودع

```
apps/
├── android/      تطبيق أندرويد — Kotlin + Jetpack Compose + Room + WorkManager
├── desktop/      تطبيق سطح المكتب — Python 3.12 + PySide6 + yt-dlp (ويندوز / لينكس / ماك)
├── web/          الموقع — HTML/CSS/JS خام + PWA (مفيش خطوة بناء)
└── ios/          تطبيق آيفون — SwiftUI (Xcode) + PWA جاهزة

services/
└── api/          خدمة التحليل والتنزيل للويب وآيفون — FastAPI + yt-dlp + ffmpeg

docs/             المعمارية وقواعد الإصدارات ونص صفحة الإصدار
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

# الموقع + الـ API (اختياري — مش مستضاف على جيت هب)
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

## ⚠️ قاعدة الإصدارات (مهمة للمطوّرين)

زر «التحقق من التحديثات» في التطبيقات بيقرأ `releases/latest` من جيت هب:

- **أندرويد** ← `Mahmoudamier/LinkToClip` → لازم **كل Release** فيه أصل اسمه `LinkToClip.apk`، والتاج يساوي `versionName`.
- **ويندوز** ← `Mahmoudamier/LinkToClip_Windows` → لازم يكون فيه `LinkToClip_Windows_Portable.zip`.

عشان كده كل منصات `LinkToClip` (أندرويد + ويندوز + لينكس + ماك) بتتنشر في **نفس الـ Release ونفس التاج**
من خلال `.github/workflows/release.yml`، وصفحة الإصدار بتتولّد من [`docs/RELEASE_NOTES.md`](docs/RELEASE_NOTES.md)
بجدول واضح لكل جهاز. لو نشرت إصدار من غير `LinkToClip.apk`، كل مستخدمي
الأندرويد هيشوفوا «فيه تحديث» والتحميل هيرجع 404. التفاصيل في [`docs/RELEASING.md`](docs/RELEASING.md).

## الترخيص

كل تطبيق بيحتفظ بترخيصه داخل فولدره — راجع `apps/*/LICENSE`. الكود متاح للاستخدام الشخصي والتعلّم.
