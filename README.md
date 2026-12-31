# Facebook Page MCP Server & CLI (Graph API v27.0)

أداة متكاملة لإدارة صفحة فيسبوك من **Antigravity (سحابيًا أو محليًا)** عبر واجهة **Meta Graph API v27.0** الرسمية:

- **بوستات نصية وروابط** (نشر فوري، مسودة، جدولة، تعديل، حذف، نشر مسودة)
- **صور** (صورة واحدة أو ألبوم متعدد من 2 لـ 10 صور، من ملف أو رابط عام، نشر أو جدولة)
- **فيديوهات عادية** (أي طول أو أبعاد — رفع مباشر حتى 20 MB، ورفع مجزأ قابل للاستكمال للملفات الأكبر من 20 MB، مع دعم صورة مصغّرة مخصصة)
- **Reels** (رفع عبر مسار `video_reels` ثلاثي المراحل على `rupload.facebook.com` باستخدام `Authorization: OAuth`، نشر أو مسودة أو جدولة)
- **Stories** (ستوري صورة أو فيديو)
- **التعليقات والإحصائيات** (قراءة التعليقات، الرد، الإخفاء/الإظهار، الحذف، وإحصائيات 2026 الحديثة بدون مقاييس `impressions`/`page_fans` الملغاة)

---

## الملفات الأساسية

| الملف | الوظيفة |
|---|---|
| `fb_client.py` | عميل Meta Graph API v27.0 (إرسال التوكن في الهيدر فقط + إخفاء التوكن من أي خطأ) |
| `server.py` | سيرفر MCP (`stdio` افتراضيًا، و`--http` للـ Streamable HTTP على `127.0.0.1`) |
| `fb_cli.py` | واجهة سطر أوامر لتشغيل كل العمليات فورًا من Antigravity السحابي |
| `tests/test_fb_client.py` | اختبارات وحدة شاملة (Mocked) |
| `mcp_config.example.json` | مثال إعداد MCP للاستخدام المحلي |

---

## خطوات استخراج Page Access Token دائم (مرة واحدة)

1. ادخل على [Meta for Developers](https://developers.facebook.com/apps/creation) وأنشئ تطبيقًا مجانيًا.
2. في شاشة **Use cases**، غيّر الفلتر إلى **All** أو **Content management** واختر **Manage everything on your Page**.
3. من القائمة الجانبية للتطبيق → **Permissions and features**، أضف الصلاحيات التالية (بتشتغل فورًا بـ **Standard Access** لصفحاتك **بدون App Review**):
   - `pages_show_list`
   - `pages_read_engagement`
   - `pages_manage_posts`
   - `pages_manage_engagement` *(للتعليقات)*
   - `read_insights` *(للإحصائيات)*
4. افتح **Graph API Explorer**، اختر تطبيقك، أضف نفس الصلاحيات، واضغط **Generate Access Token** لتحصل على Short-lived User Token.
5. *(عشان ما ينتهيش بعد ساعة)*: بدّل التوكن لـ Long-lived User Token باستخدام `App ID` و`App Secret` (من `Settings > Basic`)، وبعدها استخرج **Page Access Token** من `GET /me/accounts` — التوكن الناتج للصفحة **مش بينتهي**.
   - **أمان:** متبعتش التوكن أو `App Secret` كرسالة في الشات؛ خزّنه عبر بطاقة الاعتماد (`credential card`) داخل Antigravity فقط.

> **ملاحظة:** لو هترفع ملفات فيديو أكبر من 10 دقائق أو مساحتها كبيرة، الأفضل تحفظ رابط عام مباشر أو ترفع الملف داخل مساحة العمل، وكمان لو بتجدول **Reels** راقب حالة الريل بـ `video-status` بعد موعده (في أواخر ديسمبر 2026 بعض المستخدمين أبلغوا عن تأخر نشر الريلز المجدولة عبر API).

---

## تشغيل الاختبارات

```bash
.venv/bin/python -m unittest discover -s tests -v
```

---

## حساب Instagram Business المرتبط

تمت إضافة دعم التحقق والنشر الأساسي لحساب إنستجرام المرتبط بالصفحة (`page_config.json` يحتوي على المعرّفات غير السرية فقط — بدون أي توكنات):

- `fb_cli.py check-all` — فحص اتصال صفحة فيسبوك وحساب إنستجرام معًا
- `fb_cli.py check-ig` — بيانات حساب إنستجرام (`@rasek.hon`)
- `fb_cli.py ig-media` — عرض أحدث منشورات إنستجرام
- `fb_cli.py ig-post-photo --url URL [--caption "..."]` — نشر صورة من رابط عام
- `fb_cli.py ig-post-reel --url URL [--caption "..."] [--no-feed]` — نشر Reel من رابط عام

---

## فولدر الفيديوهات على Google Drive

- **الاسم:** `الراسخون في العلم - الفيديوهات`
- **Folder ID:** `1i9xlqxE298nOrs446FY0qqJFQA5bvHB8`
- **الرابط:** https://drive.google.com/drive/folders/1i9xlqxE298nOrs446FY0qqJFQA5bvHB8
- رفع فيديو جديد للفولدر:
  `gdrive mutate upload /path/to/video.mp4 --parent 1i9xlqxE298nOrs446FY0qqJFQA5bvHB8`
- عرض الفيديوهات:
  `gdrive readonly ls 1i9xlqxE298nOrs446FY0qqJFQA5bvHB8 --max 50`
- تحميل فيديو ونشره على فيسبوك مباشرة (بدون جعل الملف عامًا):
  `gdrive readonly download FILE_ID --out /tmp/video.mp4 && .venv/bin/python fb_cli.py upload-reel --file /tmp/video.mp4 --description "..."`
