# LinkToClip

تطبيق عربي (RTL) لتنزيل الوسائط العامة من يوتيوب وساوندكلاود وفيسبوك وإنستغرام وتيك توك وإكس (تويتر) — **مستودع واحد لكل المنصات**.

> الصق الرابط ← اختر صوت أو فيديو ← اختر الجودة ← ابدأ التحميل.

## التحميل

| المنصة | الحالة | الملف / الرابط |
| --- | --- | --- |
| 🤖 أندرويد 8.0+ | ✅ متاح | [`LinkToClip.apk`](https://github.com/Mahmoudamier/LinkToClip/releases/latest/download/LinkToClip.apk) |
| 🪟 ويندوز 10/11 (64-bit) | ✅ متاح | [`LinkToClip_Windows_Portable.zip`](https://github.com/Mahmoudamier/LinkToClip_Windows/releases/latest/download/LinkToClip_Windows_Portable.zip) |
| 🐧 لينكس | 🚧 قريبًا | AppImage / .deb — التطبيق نفسه بينبني من `apps/desktop` |
| 🌐 ويب | 🚧 قريبًا | `apps/web` + `services/api` |
| 🍎 آيفون | 🚧 قريبًا | PWA أولًا، ثم تطبيق SwiftUI على نفس الـ API |

## بنية المستودع

```
apps/
├── android/      تطبيق أندرويد — Kotlin + Jetpack Compose + Room + WorkManager
├── desktop/      تطبيق سطح المكتب — Python 3.12 + PySide6 + yt-dlp (ويندوز ولينكس)
├── web/          واجهة الويب — React + Vite + PWA (مرحلة لاحقة)
└── ios/          تطبيق آيفون — SwiftUI (مرحلة لاحقة)

services/
└── api/          خدمة التحليل والتنزيل للويب وآيفون — FastAPI + yt-dlp + ffmpeg

packages/
├── api-contract/ عقد الـ API (OpenAPI) وتوليد الـ clients
└── design-tokens/ ألوان وخطوط ومسافات واتجاه RTL مشتركة

docs/             معمارية المشروع وقواعد الإصدارات
.github/workflows/ CI/CD لكل منصة
```

كل تطبيق بيحتفظ بأدوات البناء بتاعته (Gradle / pip / npm). التوحيد في **المكان + الإصدار + الـ CI** فقط — مش في نظام البناء.

## التطوير السريع

```bash
# أندرويد (محتاج Android SDK + JDK 17)
cd apps/android && ./gradlew assembleDebug
# أو افتح فولدر apps/android في Android Studio

# سطح المكتب (ويندوز)
cd apps/desktop
py -3.12 -m venv .venv && .venv\Scripts\activate
pip install -r requirements-dev.txt
py -3.12 build/fetch_tools.py
py -3.12 src/main.py

# linux/macOS: نفس الخطوات بـ python3 و source .venv/bin/activate
```

الأوامر المختصرة في `Taskfile.yml` (محتاج [Task](https://taskfile.dev)):

```bash
task android:build     # APK
task desktop:run       # تشغيل من المصدر
task desktop:build     # حزمة بورتاج
task test              # اختبارات الوحدة لكل التطبيقات المتاحة
```

## ⚠️ قاعدة الإصدارات (مهمة)

زر «التحقق من التحديثات» في التطبيقات بيقرأ `releases/latest` من جيت هب:

- **أندرويد** ← `Mahmoudamier/LinkToClip` → لازم **كل Release** فيه أصل اسمه `LinkToClip.apk`، والتاج يساوي `versionName`.
- **ويندوز** ← `Mahmoudamier/LinkToClip_Windows` → لازم يكون فيه `LinkToClip_Windows_Portable.zip`.

لو نشرت إصدار لينكس/ويب في نفس المستودع بتاج أعلى من نسخة الأندرويد من غير APK، كل مستخدمي الأندرويد هيشوفوا «فيه تحديث» والتحميل هيرجع 404. الحلول والتفاصيل في [`docs/RELEASING.md`](docs/RELEASING.md).

## الترخيص

كل تطبيق بيحتفظ بترخيصه داخل فولدره — راجع `apps/*/LICENSE`. الكود متاح للاستخدام الشخصي والتعلّم.
