# واجب NLP رقم 16 — WhatsApp FAQ Bot

**المشروع:** Poly Books — مساعد أسئلة وأجوبة لمكتبة كتب طلابية (بيانات تجريبية قابلة للتعديل).

هذا المشروع يجمع بين مساري التكامل المطلوبين في المصادر:

- **مسار الفيديو:** Meta WhatsApp Cloud API، مع endpoint باسم `/meta-webhook`، ومتغيرات `META_TOKEN` و`META_PHONE_ID` و`META_VERIFY_TOKEN`، والنشر على GitHub وRender.
- **مسار الكتاب:** Twilio-compatible endpoint باسم `/whatsapp-webhook` يقرأ `Body` و`From` باستخدام FastAPI `Form`، ثم يبني رد TwiML باستخدام `MessagingResponse`.

كلا المسارين يستعملان قاعدة SQLite نفسها ومحرك Whoosh نفسه. ملف CSV يحتوي 14 سؤالًا وجوابًا باللغة العربية.

> **تنبيه:** Poly Books نشاط افتراضي لأغراض الواجب. أوقات الدوام وسياسة الدفع والتوصيل والإرجاع هي بيانات أمثلة ويجب تعديلها إذا استُخدم المشروع مع متجر حقيقي. لا تستخدم بيانات شخصية أو مفاتيح حقيقية في ملفات المشروع.

## 1. بنية المشروع

```text
Ass16_WhatsApp_FAQ_Bot/
├── app.py                 # FastAPI + Meta webhook + Twilio webhook
├── faq_store.py           # SQLite: إنشاء الجدول وإدخال الأسئلة
├── faq_search.py          # Whoosh: فهرسة الأسئلة وإرجاع أفضل تطابق
├── requirements.txt       # المكتبات المطلوبة
├── render.yaml            # إعداد نشر Render
├── Procfile               # أمر تشغيل خدمة الويب
├── .env.example           # أسماء متغيرات البيئة دون أسرار حقيقية
├── data/
│   └── faqs.csv           # 14 FAQ قابلة للتعديل
└── tests/
    └── test_app.py        # اختبارات الوظائف الأساسية
```

## 2. كيف يعمل النظام؟

1. يرسل المستخدم رسالة إلى رقم WhatsApp Business.
2. تستقبل Meta الرسالة وتوصل حدث webhook إلى `/meta-webhook`.
3. يستخرج التطبيق نص السؤال ورقم المرسل من JSON event.
4. تُبحث الكلمات في Whoosh index المبني من صفوف جدول SQLite.
5. إذا تجاوز أفضل تطابق حد الثقة، تُعاد الإجابة المخزنة؛ وإذا لم يتجاوز الحد، تظهر رسالة fallback بدل اختراع إجابة.
6. يرسل التطبيق الإجابة إلى Meta Graph API باستخدام `META_PHONE_ID` و`META_TOKEN`.

المسار البديل المتوافق مع شرح الكتاب هو `POST /whatsapp-webhook`. يستقبل Twilio بيانات Form-encoded (`Body`, `From`) ويعيد XML صالحًا باستخدام `MessagingResponse`.

## 3. المتطلبات

- Python 3.10 أو أحدث.
- حساب GitHub.
- حساب Render.
- حساب Meta for Developers وWhatsApp Business Platform لاختبار مسار الفيديو.
- (اختياري لمسار الكتاب) حساب Twilio WhatsApp Sandbox.

## 4. التشغيل على Windows

على Windows يمكنك تشغيل `setup_windows.bat` بالنقر المزدوج؛ سينشئ البيئة الافتراضية ويثبت المكتبات وينشئ ملف `.env` من المثال. أو نفّذ يدويًا من PowerShell داخل مجلد المشروع:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

افتح `.env` وأدخل بيانات Meta الخاصة بحسابك. لا تضع Access Token في GitHub ولا ترسله في المحادثات.

شغّل التطبيق محليًا بالنقر المزدوج على `run_windows.bat`، أو من PowerShell:

```powershell
uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

روابط الفحص:

- `http://127.0.0.1:8000/` — حالة التطبيق وعدد الأسئلة.
- `http://127.0.0.1:8000/health` — فحص الصحة.
- `http://127.0.0.1:8000/docs` — توثيق FastAPI.
- `http://127.0.0.1:8000/faqs` — عرض الأسئلة التجريبية.
- `http://127.0.0.1:8000/privacy` — صفحة سياسة الخصوصية المطلوبة في إعداد تطبيق Meta.

## 5. تشغيل الاختبارات

```powershell
python -m pytest -q
```

اختبار مسار Twilio يتطلب تثبيت المكتبات من `requirements.txt`. في حال عدم تثبيت `twilio` سيتخطى الاختبار هذا المسار.

## 6. النشر على GitHub

أنشئ مستودعًا جديدًا باسم مثل `poly-books-whatsapp-bot`، ثم من داخل مجلد المشروع نفّذ:

```powershell
git init
git add .
git commit -m "Build WhatsApp FAQ bot for NLP Assignment 16"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/poly-books-whatsapp-bot.git
git push -u origin main
```

استبدل `YOUR-USERNAME` باسم حسابك. تأكد أن `.env` وملفات قاعدة البيانات لا تظهر ضمن الملفات المرفوعة؛ `.gitignore` يستثنيها.

## 7. نشر FastAPI على Render — كما في الفيديو

1. افتح Render واختر **New → Web Service**.
2. اربط حساب GitHub واختر مستودع `poly-books-whatsapp-bot`.
3. اختر Runtime: `Python`.
4. Build Command:

```text
pip install -r requirements.txt
```

5. Start Command:

```text
uvicorn app:app --host 0.0.0.0 --port $PORT
```

6. في Environment أضف المتغيرات:

| Key | Value |
|---|---|
| `META_TOKEN` | Access Token الخاص بك من Meta |
| `META_PHONE_ID` | Phone Number ID الخاص برقم WhatsApp الخاص بك |
| `META_VERIFY_TOKEN` | نص سري تختاره أنت وتدخله نفسه في Meta |
| `META_API_VERSION` | `v27.0` (قابل للتغيير حسب النسخة المتاحة لحسابك) |
| `META_APP_SECRET` | App Secret، اختياري لكنه موصى به للتحقق من توقيع webhook |
| `BUSINESS_NAME` | `Poly Books – مكتبة الكتب الطلابية` |

لا تستخدم قيم الفيديو أو Access Token الظاهر فيه؛ أنشئ بياناتك أنت من حساب Meta الخاص بك.

بعد نجاح النشر، افتح رابط Render الأساسي. يجب أن ترى JSON يحتوي `status: ok` وعدد FAQ يساوي 14.

## 8. إعداد Meta WhatsApp Cloud API — كما في الفيديو

1. افتح Meta for Developers وأنشئ App جديدًا.
2. اختر use case الخاص بـ **Connect with customers through WhatsApp**.
3. أكمل إعداد WhatsApp وأضف/اختر WhatsApp Business Account ورقم الاختبار الذي يوفره Meta.
4. انسخ **Phone Number ID** وأنشئ Access Token بصلاحية إرسال/استقبال رسائل WhatsApp، ثم أضفهما في Render كـ `META_PHONE_ID` و`META_TOKEN`.
5. من إعدادات Webhooks في تطبيق Meta استخدم:

```text
Callback URL: https://YOUR-RENDER-SERVICE.onrender.com/meta-webhook
Verify token: نفس قيمة META_VERIFY_TOKEN في Render
```

6. اضغط Verify and Save، ثم اشترك في حقل `messages`.
7. من Graph API Explorer أرسل طلب POST إلى:

```text
/{YOUR_WABA_ID}/subscribed_apps
```

باستخدام Access Token مناسب. معرّف WABA مختلف عن Phone Number ID؛ لا تخلط بينهما.
8. ضع رابط الخصوصية في إعدادات التطبيق:

```text
https://YOUR-RENDER-SERVICE.onrender.com/privacy
```

9. جرّب إرسال كلمة «مرحبا» إلى رقم الاختبار من هاتفك بعد إضافته ضمن المستلمين المسموحين في إعدادات WhatsApp التجريبية. ثم جرّب سؤالًا من الأسئلة الأربعة عشر وسؤالًا خارج الموضوع للتأكد من عمل fallback.

> قد تتطلب Meta إكمال متطلبات التطبيق/الحساب قبل النشر العام. الاختبار برقم Meta التجريبي يختلف عن ربط رقم تجاري فعلي.

## 9. مسار Twilio المطلوب في الكتاب (اختياري وموجود في الكود)

إذا كان التقييم يتطلب تنفيذ الكتاب حرفيًا:

1. أنشئ Twilio WhatsApp Sandbox وأضف هاتفك وفق تعليمات Sandbox.
2. اجعل Incoming Message Webhook يشير إلى:

```text
https://YOUR-RENDER-SERVICE.onrender.com/whatsapp-webhook
```

3. Twilio يرسل `Body` و`From` كحقول Form-encoded.
4. التطبيق يبحث في نفس SQLite/Whoosh ثم يرجع `MessagingResponse` كـ `application/xml`.

اختبار endpoint محليًا يتم باستخدام `data=` وليس `json=`:

```powershell
$body = @{ Body = "كيف أطلب كتابًا؟"; From = "whatsapp:+970599000000" }
Invoke-WebRequest -Uri http://127.0.0.1:8000/whatsapp-webhook -Method Post -Body $body
```

للتجربة على Twilio Sandbox من خارج جهازك، استخدم رابط Render أو نفق HTTPS مثل ngrok أثناء التطوير المحلي.

## 10. تعديل الأسئلة والأجوبة

افتح `data/faqs.csv`، وعدّل الصفوف مع الإبقاء على عمودي `question` و`answer`. يجب أن يبقى العدد 10 أو أكثر. إذا سبق أن أنشأت قاعدة البيانات محليًا، أوقف التطبيق واحذف `data/faq_bot.db` ثم أعد التشغيل ليعيد إدخال بيانات CSV الجديدة.

## 11. ربط مكونات الواجب بالمطلوب

| متطلب الفصل | الملف/المكوّن |
|---|---|
| 10 FAQ على الأقل | `data/faqs.csv` (14 صفًا) |
| SQLite table | `faq_store.py` |
| Whoosh retrieval + threshold | `faq_search.py` |
| TwiML + MessagingResponse | `/whatsapp-webhook` في `app.py` |
| Form-encoded `Body` و`From` | FastAPI `Form(...)` في `app.py` |
| Meta webhook كما في الفيديو | `/meta-webhook` في `app.py` |
| Graph API send message | `send_meta_message()` في `app.py` |
| GitHub + Render | خطوات النشر أعلاه و`render.yaml` |
| اختبار | `tests/test_app.py` |

## 12. حدود ما تم إنجازه

حزمة المشروع جاهزة محليًا ويمكن اختبار مساراتها الأساسية. **لم يتم ربط حساب Meta أو Twilio نيابة عنك ولم يتم نشرها على حساب GitHub/Render الخاص بك**؛ هذه الخطوات تتطلب حساباتك ورموزًا سرية لا يجوز وضعها داخل الأرشيف. بعد إدخال مفاتيحك وإتمام ربط webhook، يجب إجراء اختبار الرسائل من هاتفك كما يطلب الفصل.


## ملاحظة مهمة لواجهة Twilio Trial الجديدة

الواجهة الجديدة **Try out WhatsApp** لا تدعم إرجاع TwiML XML مباشرة من رد الـWebhook. لذلك أضفنا مسارًا إضافيًا للتجربة: `POST /whatsapp-tryout-webhook`. يستقبل `Body` و`From` و`To` من Twilio، يبحث عن الإجابة في SQLite/Whoosh، ثم يرسلها عبر Twilio Messages API ويرجع HTTP 200 عاديًا.

- استخدم في صفحة **Receive a message** > **Custom** هذا الرابط: `https://YOUR-RENDER-APP.onrender.com/whatsapp-tryout-webhook`، والطريقة `HTTP POST`.
- أضف `TWILIO_ACCOUNT_SID` و`TWILIO_AUTH_TOKEN` في Render Environment فقط. لا ترفعها إلى GitHub ولا ترسلها في المحادثات.
- احتفظ بالمسار الأصلي `/whatsapp-webhook`؛ فهو ما زال ينفذ متطلبات الكتاب حرفيًا باستخدام FastAPI Form و`MessagingResponse` وTwiML.
- ردود WhatsApp الحرة مسموحة داخل نافذة خدمة العميل التي تستمر 24 ساعة بعد رسالة المستخدم، لكن حساب Trial قد يفرض قيودًا إضافية على الرسائل الصادرة. إذا رفضت API الإرسال، راجع رمز الخطأ في Render Logs.
