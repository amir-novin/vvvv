VLESS Manager
پنل ساده با دو بخش Inbounds و Clients.
استقرار روی Railway
فایل‌ها را در یک مخزن GitHub آپلود کن.
Railway → New Project → Deploy from GitHub Repo.
برای سرویس یک Volume بساز و آن را روی `/data` متصل کن.
در Variables مقدار `PANEL_PASSWORD` و `SESSION_SECRET` را با رمزهای قوی تنظیم کن.
Deploy کن و دامنه عمومی را باز کن.
اجرای محلی
```bash
docker build -t vless-manager .
docker run -p 8000:8000 -e PANEL_PASSWORD='strong-password' -e SESSION_SECRET='long-random-secret' -v vless-data:/data vless-manager
```
نکته مهم
این برنامه فقط مدیریت Inbound/Client، تولید UUID، لینک VLESS و خروجی JSON تنظیمات Xray را انجام می‌دهد؛ Xray Core را اجرا نمی‌کند. برای سرویس واقعی، Xray باید روی VPS یا سروری با پورت ورودی قابل‌دسترسی اجرا شود. Railway معمولاً سرویس وب HTTP ارائه می‌دهد و نباید فرض کرد پورت دلخواه TCP/UDP ورودی تونل را در اختیار می‌گذارد. برای TLS نیز دامنه و گواهی معتبر و تنظیم TLS در سمت Xray لازم است.
