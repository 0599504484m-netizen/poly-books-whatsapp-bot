# خطوات ربط Twilio Trial بعد هذا التحديث

1. استخرج محتويات هذا الملف فوق مجلد مشروعك الحالي `Ass #16` واختر استبدال الملفات. لا تحذف مجلد `.git` ولا `.venv` ولا `data`.
2. شغّل الاختبارات: ` .\.venv\Scripts\python.exe -m pytest -v `
3. ارفع التعديل إلى GitHub:

```powershell
git add app.py .env.example README_AR.md tests/test_app.py
git commit -m "Add Twilio Trial Tryout webhook"
git push
```

4. في Render افتح الخدمة `poly-books-whatsapp-bot` ثم Manual Deploy > Deploy latest commit.
5. في Render > Environment أضف متغيرين:
   - `TWILIO_ACCOUNT_SID`: من لوحة Twilio (Account SID).
   - `TWILIO_AUTH_TOKEN`: من Twilio > API keys & auth tokens / Account Auth Token. هذا سر ولا ترسله لأحد.
6. افتح Twilio > Try out WhatsApp > Receive a message. اختر Custom.
7. أدخل في Webhook URL:

```text
https://poly-books-whatsapp-bot.onrender.com/whatsapp-tryout-webhook
```

8. اترك Request method على HTTP POST واضغط Save.
9. أرسل من هاتفك خلال نافذة المحادثة سؤالًا مثل: «كيف أطلب كتابًا؟».

إذا ظهر فشل من Twilio API، افتح Render > Logs وانسخ رسالة الخطأ أو رمزها فقط، دون أي SID أو Auth Token.
