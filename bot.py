import logging
import os

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=os.getenv("LOG_LEVEL", "INFO"),
)
log = logging.getLogger("isamu-social-ai")

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
AI_MODEL = os.getenv("AI_MODEL", "gpt-4.1-mini")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is required")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    name = user.first_name if user else "do‘st"
    await update.message.reply_text(
        f"Salom, {name}! 👋\n\n"
        "Men ISAMU SOCIAL AI botiman. Savolingizni yozing.\n"
        "/help — yordam\n"
        "/status — bot holati"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "ISAMU SOCIAL AI yordam markazi\n\n"
        "• Oddiy xabar yuboring — AI yoqilgan bo‘lsa javob beraman.\n"
        "• /start — botni boshlash\n"
        "• /status — xizmat holati"
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ai_state = "yoqilgan" if OPENAI_API_KEY else "sozlanmagan"
    await update.message.reply_text(f"Bot ishlayapti ✅\nAI: {ai_state}")


async def answer_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    if not OPENAI_API_KEY:
        await update.message.reply_text(
            "Xabaringiz qabul qilindi ✅\n"
            "AI javoblarini yoqish uchun admin OPENAI_API_KEY ni Render’da sozlashi kerak."
        )
        return

    try:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=OPENAI_API_KEY)
        response = await client.responses.create(
            model=AI_MODEL,
            instructions=(
                "You are ISAMU SOCIAL AI, a helpful, concise assistant. "
                "Reply in the same language as the user. Do not claim to perform "
                "social-media actions unless an integration actually completed them."
            ),
            input=update.message.text,
            max_output_tokens=500,
        )
        answer = response.output_text.strip() or "Hozir javob tayyorlay olmadim."
        await update.message.reply_text(answer[:4000])
    except Exception:
        log.exception("AI response failed")
        await update.message.reply_text("AI javobida xatolik yuz berdi. Keyinroq urinib ko‘ring.")


async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id if update.effective_user else 0
    if not ADMIN_ID or user_id != ADMIN_ID:
        await update.message.reply_text("Bu buyruq faqat admin uchun.")
        return
    await update.message.reply_text(
        "ISAMU SOCIAL AI — Admin\n"
        "Bot: faol ✅\n"
        f"AI: {'faol' if OPENAI_API_KEY else 'API kaliti kutilmoqda'}"
    )


def main() -> None:
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer_message))
    log.info("ISAMU SOCIAL AI bot started")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
