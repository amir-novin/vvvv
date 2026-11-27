# VLESS Manager for Railway

پنل ساده فارسی با دو بخش Inbounds و Clients. هسته Xray نیز در همان Docker container اجرا می‌شود.

## راه‌اندازی

1. پروژه را از همین GitHub repo در Railway Deploy کن.
2. در Variables این موارد را تنظیم کن:
   - `PANEL_PASSWORD`: رمز ورود دلخواه و قوی
   - `SESSION_SECRET`: یک رشته تصادفی طولانی
   - `DB_PATH=/data/panel.db`
   - `XRAY_CONFIG=/data/xray.json`
   - `XRAY_LISTEN_PORT=10000`
   - `COOKIE_SECURE=true`
3. در Settings → Volumes یک Volume بساز و Mount Path را `/data` قرار بده.
4. در Settings → Networking، قابلیت TCP Proxy را برای پورت داخلی `10000` فعال کن.
5. بعد از Deploy، دامنه HTTP سرویس را باز کن و با `PANEL_PASSWORD` وارد شو.
6. Inbound را ایجاد کن و سپس در بخش Clients کاربر جدید بساز.

## نکته فنی

این نسخه یک Inbound از نوع VLESS/TCP بدون TLS روی پورت داخلی 10000 اجرا می‌کند. لینک‌ها از دامنه و پورت TCP Proxy عمومی Railway استفاده می‌کنند. متغیرهای `RAILWAY_TCP_PROXY_DOMAIN` و `RAILWAY_TCP_PROXY_PORT` برای ساخت لینک استفاده می‌شوند. اگر Railway آن‌ها را به سرویس نداد، دو متغیر `VLESS_PUBLIC_HOST` و `VLESS_PUBLIC_PORT` را با آدرس و پورت TCP Proxy پر کن.
این نمونه TLS ندارد و نباید برای اطلاعات حساس در نظر گرفته شود. Volume روی `/data` برای نگه‌داری دیتابیس ضروری است.
