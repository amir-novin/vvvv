# VLESS Manager

پنل ساده فارسی با دو بخش **Inbounds** و **Clients**.

## استقرار روی Railway

1. در Railway یک پروژه جدید از همین GitHub repository بساز.
2. در تنظیمات همان سرویس، یک **Volume** بساز و Mount Path را دقیقاً روی `/data` قرار بده تا دیتابیس بعد از Deploy از بین نرود.
3. در بخش **Variables** این متغیرها را اضافه کن:

   - `PANEL_PASSWORD`: رمز ورود دلخواه و قوی پنل
   - `SESSION_SECRET`: یک رشته تصادفی و طولانی برای امن‌کردن نشست‌ها
   - `DB_PATH`: مقدار `/data/panel.db`
   - `COOKIE_SECURE`: مقدار `true`

4. سرویس را Deploy کن و دامنه عمومی Railway را باز کن.
5. با مقداری که برای `PANEL_PASSWORD` گذاشتی وارد شو.

Railway متغیر `PORT` را در زمان اجرا ارائه می‌کند و Dockerfile از همان پورت استفاده می‌کند.

## اجرای محلی با Docker

```bash
docker build -t vless-manager .
docker run -p 8000:8000 \
  -e PANEL_PASSWORD='choose-a-strong-password' \
  -e SESSION_SECRET='replace-with-a-long-random-secret' \
  -e DB_PATH='/data/panel.db' \
  -v vless-data:/data \
  vless-manager
```

## نکته مهم درباره VLESS

این مخزن یک **پنل مدیریتی** است: Inbound و Client ثبت می‌کند، UUID و لینک VLESS می‌سازد و خروجی JSON سازگار با Xray ارائه می‌دهد. خود برنامه **Xray Core را اجرا نمی‌کند** و Deploy کردن آن روی Railway به‌تنهایی یک تونل VLESS فعال ایجاد نمی‌کند. برای اتصال واقعی، باید Xray روی سروری با پورت ورودی قابل‌دسترسی اجرا و با خروجی پنل تنظیم شود. پورت وب Railway را نباید با پورت ورودی تونل یکی فرض کرد.
