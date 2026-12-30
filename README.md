# ISAMU Kimi Telegram Bot

Telegram bot boshqaruv paneli va Kimi AI chat. Web App interfeysi yo‘q — barcha sozlamalar Telegram ichidagi inline tugmalar orqali boshqariladi.

## Telegram ichidagi sozlamalar
- AI yoqish/o‘chirish
- Auto-javob yoqish/o‘chirish
- Kimi modelini tanlash
- Javob uslubini almashtirish
- Suhbat xotirasini tozalash
- Bot holatini ko‘rish

## Render Environment
Quyidagi qiymatlarni Render → Environment bo‘limida sozlang:
- BOT_TOKEN — BotFather bergan bot tokeni
- ADMIN_ID — boshqaruv huquqi beriladigan Telegram numeric user ID
- KIMI_API_KEY — Moonshot/Kimi API kaliti
- KIMI_MODEL — ixtiyoriy; default: kimi-k2.5
- KIMI_BASE_URL — ixtiyoriy; default: https://api.moonshot.ai/v1

Hech qachon token yoki API kalitni GitHub kodiga yozmang yoki chatga yubormang.

## Ishga tushirish
`pip install -r requirements.txt`
`python bot.py`

## Muhim cheklov
Telegram bot faqat o‘ziga yuborilgan xabarlarni, shuningdek ruxsat berilgan guruhlardagi xabarlarni ko‘ra oladi. U oddiy shaxsiy Telegram akkaunti o‘rnida boshqa odamlarga DM yubora olmaydi. Bu loyiha botning o‘z chatida Kimi AI javoblarini beradi.
