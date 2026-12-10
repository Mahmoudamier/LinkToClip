## ✅ نزّل النسخة اللي تناسب جهازك

> 🌐 **رابط واحد بس؟** افتح **[mahmoudamier.github.io/LinkToClip](https://mahmoudamier.github.io/LinkToClip/)** —
> الصفحة بتقرأ نوع جهازك وتبدأ تحميل الملف الصح تلقائيًا من **آخر إصدار**.

كل الملفات في الإصدار ده في صفحة واحدة، والتحميل مباشر.
**اختار جهازك من الجدول واضغط على اسم الملف.**

### 📱 موبايل

| # | جهازك | الملف | بعد التحميل |
|:-:|-------|-------|-------------|
| 1 | **أندرويد 8.0+** | **[LinkToClip.apk](https://github.com/{{REPO}}/releases/download/{{TAG}}/LinkToClip.apk)** | افتح الملف ← اسمح بـ«تثبيت من هذا المصدر» ← تثبيت |
| 2 | آيفون / آيباد | — | لسه مفيش ملف جاهز للتحميل — التفاصيل في الملاحظات تحت |

### 💻 كمبيوتر

| # | جهازك | الملف | بعد التحميل |
|:-:|-------|-------|-------------|
| 3 | **ويندوز 10/11** | **[LinkToClip_Windows_Portable.zip](https://github.com/{{REPO}}/releases/download/{{TAG}}/LinkToClip_Windows_Portable.zip)** | فك الضغط ← شغّل `LinkToClip_Windows.exe` ← لو ظهر تحذير: **More info** ← **Run anyway** |
| 4 | **ماك — Apple Silicon** (M1 فأحدث) | **[LinkToClip-macos-arm64.zip](https://github.com/{{REPO}}/releases/download/{{TAG}}/LinkToClip-macos-arm64.zip)** | فك الضغط ← اسحب `LinkToClip.app` لمجلد Applications ← أول مرة: كليك يمين ← **Open** |
| 5 | **ماك — Intel** | **[LinkToClip-macos-x86_64.zip](https://github.com/{{REPO}}/releases/download/{{TAG}}/LinkToClip-macos-x86_64.zip)** | نفس خطوات نسخة Apple Silicon بالظبط |
| 6 | **لينكس x86_64** | **[LinkToClip-linux-x86_64.AppImage](https://github.com/{{REPO}}/releases/download/{{TAG}}/LinkToClip-linux-x86_64.AppImage)** | كليك يمين ← Properties ← **Allow executing** ← Open |

> **مش متأكد من نوع الماك؟** من قائمة Apple ← **About This Mac**:
> لو مكتوب `Apple M…` نزّل نسخة **Apple Silicon**، ولو مكتوب `Intel` نزّل نسخة **Intel**.

> **لينكس:** فيه كمان حزمة [`.deb`](https://github.com/{{REPO}}/releases/download/{{TAG}}/LinkToClip-linux-amd64.deb)
> (`sudo apt install ./LinkToClip-linux-amd64.deb`) وأرشيف
> [`.tar.gz`](https://github.com/{{REPO}}/releases/download/{{TAG}}/LinkToClip-linux-x86_64.tar.gz) للمتقدّمين.

### ⚠️ ترتيب الملفات تحت أبجدي

جيت هب بيعرض الملفات في قسم **Assets** بالترتيب الأبجدي، مش حسب الجهاز.
متقلقش — الجدول فوق هو المرجع، وكل رابط فيه بيحمّل الملف الصح على طول.

> ⛔ **متستخدمش** `Source code (zip)` أو `Source code (tar.gz)` اللي تحت —
> دي كود المصدر للمطوّرين، مش نسخة جاهزة للتشغيل.

### 📌 ملاحظات

- **آيفون:** كود التطبيق جاهز في `apps/ios`، لكنه محتاج خادم `services/api` شغّال + Mac + Xcode للبناء — مفيش ملف جاهز للتحميل في الإصدار ده.
- **الموقع:** موجود في `apps/web` وبشتغل مع خدمة `services/api` (Docker) — مش مستضاف على جيت هب.
- **التحديث:** تطبيق أندرويد بيتحدّث من نفسه من الإصدار ده، وتطبيق ويندوز بيتحدّث من نفسه من مستودع `LinkToClip_Windows` (نفس ملف الـZIP).
- **التحقق من الملفات:** [SHA256SUMS.txt](https://github.com/{{REPO}}/releases/download/{{TAG}}/SHA256SUMS.txt)
