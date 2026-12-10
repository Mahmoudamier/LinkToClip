# الإصدارات

## القاعدة الذهبية

التطبيقات بتقرأ `api.github.com/repos/<repo>/releases/latest` — و`latest` عند جيت هب
معناها **آخر Release عادي غير draft وغير prerelease**، بغض النظر عن إن كان فيه الملف
اللي التطبيق بيدور عليه ولا لأ.

| التطبيق | المستودع | الأصل المطلوب | مقارنة النسخة |
| --- | --- | --- | --- |
| أندرويد | `Mahmoudamier/LinkToClip` | `LinkToClip.apk` | `tag_name` مقابل `versionName` |
| ويندوز | `Mahmoudamier/LinkToClip_Windows` | `LinkToClip_Windows_Portable.zip` | `tag_name` مقابل `APP_VERSION` |

يعني:

- ❌ ريلز لينكس بتاج `v1.2.0` في مستودع `LinkToClip` من غير APK → مستخدمو أندرويد
  هيشوفوا «تحديث متاح» والتحميل 404.
- ❌ تاج مالوش رقم في الأول (`desktop-1.2.0`) → النسخة بتتحسب 0، فالنتيجة «أنت محدّث»
  ومش هتظهر تحديثات أندرويد حقيقية.
- ✅ التاج لازم يبدأ برقم = نسخة التطبيق (`v1.2.0`).

## نموذج الإصدار الموصى به: إصدار موحّد

تاج واحد للمنتج، وكل الأصول مع بعض:

```
v1.2.0
├── LinkToClip.apk
├── LinkToClip_Windows_Portable.zip
├── LinkToClip-linux-x86_64.AppImage
├── LinkToClip-linux-amd64.deb
├── LinkToClip-linux-x86_64.tar.gz
├── LinkToClip-macos-arm64.zip
├── LinkToClip-macos-x86_64.zip
└── SHA256SUMS.txt
```

`release.yml` بيبني الأصول دي كلها من تاج واحد ويرفض النشر لو أي أصل ناقص
(أندرويد ← `android`، ويندوز ← `windows`، لينكس ← `linux`، ماك ← `macos` ×2).

شروط:

1. `apps/android/app/build.gradle.kts` → `versionName = "1.2.0"` و`versionCode` يزيد.
2. `apps/desktop/src/app/constants.py` → `APP_VERSION = "1.2.0"`.
3. الـ CI بيرفض النشر لو التاج مش مطابق لـ`versionName` (خطوة `verify tag`).

## البديل: إصدارات منفصلة لكل منصة

لو مش عايز ترفع رقم كل التطبيقات مع بعض:

- خلي ريلز الأندرويد في `LinkToClip` زي ما هي (تاج = نسخة أندرويد + APK).
- أي ريلز تاني (لينكس/ويب) انشره كـ **pre-release** في نفس المستودع
  (`gh release create v1.2.0-linux --prerelease`). جيت هب بيتجاهلها في `latest`،
  فمفيش تأثير على الأندرويد.
- الويندوز يفضل ينشر في `LinkToClip_Windows` (وده اللي الريبو ده بيعمله أصلًا).

## الأسرار المطلوبة في GitHub Actions

| Secret | الاستخدام |
| --- | --- |
| `ANDROID_KEYSTORE_B64` | `release/*.jks` بترميز base64 |
| `ANDROID_KEYSTORE_PASSWORD` | كلمة سر المخزن |
| `ANDROID_KEY_ALIAS` | اسم المفتاح (default: `mediaflow`) |
| `ANDROID_KEY_PASSWORD` | كلمة سر المفتاح |

الـ workflow بيكتب `local.properties` وقت البناء — **مش** بيتخزن في المستودع.

## مزامنة إصدار ويندوز إلى مستودع التوزيع

لأن محدّث الويندوز بيقرأ من `LinkToClip_Windows`، بعد نشر الـ release:

```bash
gh release create v1.2.0 \
  "LinkToClip_Windows_Portable.zip" \
  --repo Mahmoudamier/LinkToClip_Windows \
  --title "LinkToClip 1.2.0" \
  --notes "نفس ملاحظات الإصدار الرئيسي"
```

(أو انسخ الـ release من واجهة جيت هب.) مستودع `LinkToClip_Windows` يفضل **مؤرشف
للقراءة** بعد كده — أرشفة المستودع مش بتمسح الـ releases، فالروابط بتفضل شغالة.

## قائمة تحقق قبل النشر

- [ ] رقم الإصدار متطابق في التاج + Gradle + `constants.py`.
- [ ] `task test` أخضر.
- [ ] APK موقّع بنفس المفتاح (التحديثات بتركب فوق بعضها).
- [ ] أسماء الأصول بالحرف زي الجدول أعلاه.
- [ ] `LinkToClip.apk` مرفوع على **آخر** release عادي.
- [ ] نسختا ماك (`arm64` و`x86_64`) موجودتين في نفس الـ release.
- [ ] `LinkToClip-linux-*.AppImage` و`.deb` و`.tar.gz` موجودين.
- [ ] الـ release متزامن في `LinkToClip_Windows`.
