# LinkToClip API

خدمة صغيرة (FastAPI) بتحوّل منطق تطبيق سطح المكتب إلى HTTP، عشان **الموقع** و**تطبيق الآيفون** يقدروا ينزّلوا.
مفيش أي منطق مكرر: التحليل والصيغ بيتجابوا من `apps/desktop/src` نفسه.

## التشغيل محليًا

```bash
cd services/api
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
uvicorn ltc_api.main:app --port 8787 --reload
```

- الموقع: http://localhost:8787
- توثيق الـ API: http://localhost:8787/api/docs
- فحص الصحة: http://localhost:8787/api/health

لازم يكون **FFmpeg** متاح على PATH (أو داخل `apps/desktop/tools/`).

## Docker

```bash
# من جذر المستودع
docker build -f services/api/Dockerfile -t linktoclip-api .
docker run --rm -p 8787:8787 linktoclip-api
```

## المتغيرات

| المتغير | الافتراضي | المعنى |
| --- | --- | --- |
| `LTC_PORT` | `8787` | منفذ التشغيل |
| `LTC_WORK_DIR` | `~/.cache/linktoclip-api` | مجلد الملفات المؤقتة |
| `LTC_JOB_TTL` | `3600` | عمر المهمة بالثواني قبل الحذف |
| `LTC_MAX_CONCURRENT` | `3` | أقصى تنزيلات متزامنة |
| `LTC_MAX_QUEUE` | `60` | أقصى مهام في الانتظار |
| `LTC_MAX_FILESIZE` | غير محدود | مثال: `800M` |
| `LTC_RATE_ANALYZE` | `60` | تحليل/ساعة لكل IP |
| `LTC_RATE_DOWNLOAD` | `20` | تنزيل/ساعة لكل IP |
| `LTC_CORS_ORIGINS` | `*` | نطاقات مسموحة (مفصولة بفاصلة) |
| `LTC_TRUST_PROXY` | `0` | فعّلها لو خلف Nginx/Cloudflare |

## الـ endpoints

| Method | Path | الوظيفة |
| --- | --- | --- |
| `POST` | `/api/analyze` | `{url}` → تفاصيل + صيغ فيديو/صوت |
| `POST` | `/api/download` | `{url, mode, quality, items?}` → مهمة |
| `GET` | `/api/jobs/{id}` | حالة المهمة والتقدم |
| `POST` | `/api/jobs/{id}/cancel` | إلغاء |
| `GET` | `/api/jobs/{id}/file` | تحميل الملف الناتج |
| `GET` | `/api/health` | حالة الخدمة و FFmpeg |
| `GET` | `/api/platforms` | المنصات المدعومة |

> السيرفر **لا يثق** بالـ selector القادم من العميل: بيعيد التحليل ويختار الصيغة بنفسه.
> كل الملفات مؤقتة وبتُحذف بعد `LTC_JOB_TTL`، ومفيش أي تخزين دائم.

## نشر سريع

- أي VPS: `docker run -d --restart=always -p 8787:8787 linktoclip-api` + Nginx/Cloudflare.
- Fly.io / Render / Railway: نفس الـ Dockerfile.
- خلّي `LTC_TRUST_PROXY=1` لو ورا بروكسي، واضبط `LTC_CORS_ORIGINS` على نطاق الموقع.
