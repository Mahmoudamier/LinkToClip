# LinkToClip — iOS

تطبيق آيفون حقيقي بنفس واجهة وتجربة أندرويد/سطح المكتب، بيستخدم نفس خدمة `services/api`
اللي بيشغّل الموقع. مفيش أي منطق مكرر: التحليل والصيغ والتنزيل كلها على الخادم.

## أسرع طريقة للناس دلوقتي: PWA

الموقع (`apps/web`) نفسه بيتثبت على الآيفون من **Safari ← مشاركة ← إضافة إلى الشاشة الرئيسية**،
وبيشتغل بملء الشاشة زي أي تطبيق، من غير App Store ولا حساب Apple.
ده المتاح فعلًا لأي حد يفتح الرابط.

## نسخة Xcode (App Store / TestFlight)

محتاج **Mac + Xcode 15+**. مفيش طريقة تبني أو توقّع تطبيق iOS من ويندوز.

```bash
brew install xcodegen          # مرة واحدة
cd apps/ios
xcodegen generate
open LinkToClip.xcodeproj
```

1. افتح `LinkToClip/Theme.swift` وغيّر `AppConfig.defaultAPIBase` لعنوان الـ API بتاعك
   (أو سيبه، والمستخدم يقدر يغيّره من شاشة الإعدادات داخل التطبيق).
2. في Xcode: اختار Team بتاعك في Signing & Capabilities.
3. شغّل على جهازك، أو Archive → Distribute App → App Store Connect.
4. للنشر العام محتاج **Apple Developer Program** (99$ سنويًا) + مراجعة Apple.

## الملفات

| الملف | الوظيفة |
| --- | --- |
| `LinkToClip/HomeView.swift` | الشاشة الرئيسية: لصق + تحليل |
| `LinkToClip/MediaView.swift` | النتيجة + قوائم التشغيل + اختيار الجودة |
| `LinkToClip/JobView.swift` | تقدم التحميل + فتح الملف في Safari/Files |
| `LinkToClip/APIClient.swift` | عميل الـ API (نفس endpoints الموقع) |
| `LinkToClip/Models.swift` | نفس حقول JSON اللي بيرجعها الخادم |
| `LinkToClip/SettingsView.swift` | عنوان الخادم + معلومات |
| `tools/make_icon.py` | يولّد أيقونة 1024 من لوجو المشروع |

## الأيقونة

```bash
python apps/ios/tools/make_icon.py
```
