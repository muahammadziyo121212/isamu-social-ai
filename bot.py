import asyncio
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from openai import AsyncOpenAI
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("isamu-kimi-bot")

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
KIMI_API_KEY = os.getenv("KIMI_API_KEY", "")
KIMI_BASE_URL = os.getenv("KIMI_BASE_URL", "https://api.moonshot.ai/v1")
DEFAULT_MODEL = os.getenv("KIMI_MODEL", "kimi-k2.5")
PORT = int(os.getenv("PORT", "10000"))

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is required")

state = {
    "ai_enabled": True,
    "auto_reply": True,
    "model": DEFAULT_MODEL,
    "style": "friendly",
    "history": {},
}

STYLES = {
    "friendly": "Do‘stona, tabiiy va qisqa javob ber.",
    "concise": "Juda qisqa va aniq javob ber.",
    "detailed": "Batafsil, tushunarli va tartibli javob ber.",
}
MODELS = ["kimi-k2.5", "kimi-k2-turbo-preview", "kimi-k2-thinking"]


def is_admin(update: Update) -> bool:
    user = update.effective_user
    return bool(user and ADMIN_ID and user.id == ADMIN_ID)


def main_keyboard() -> InlineKeyboardMarkup:
    ai = "🟢 AI: YOQILGAN" if state["ai_enabled"] else "🔴 AI: O‘CHIQ"
    auto = "🟢 Auto-javob: YOQILGAN" if state["auto_reply"] else "⚪ Auto-javob: O‘CHIQ"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(ai, callback_data="toggle_ai")],
        [InlineKeyboardButton(auto, callback_data="toggle_auto")],
        [InlineKeyboardButton("🧠 Model: " + state["model"], callback_data="models")],
        [InlineKeyboardButton("✍️ Javob uslubi: " + state["style"], callback_data="style")],
        [InlineKeyboardButton("🧹 Suhbat xotirasini tozalash", callback_data="clear_memory")],
        [InlineKeyboardButton("📊 Holat", callback_data="status")],
    ])


def settings_text() -> str:
    key_state = "✅ sozlangan" if KIMI_API_KEY else "❌ KIMI_API_KEY kiritilmagan"
    return (
        "⚙️ ISAMU KIMI — SOZLAMALAR\n\n"
        f"AI: {'Yoqilgan' if state['ai_enabled'] else 'O‘chiq'}\n"
        f"Auto-javob: {'Yoqilgan' if state['auto_reply'] else 'O‘chiq'}\n"
        f"Model: {state['model']}\n"
        f"Uslub: {state['style']}\n"
        f"Kimi API: {key_state}\n\n"
        "Pastdagi tugmalar orqali boshqar."
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "Salom! Men ISAMU Kimi AI botman. 🤖\n"
        "Kimi AI bilan suhbatlashishing va sozlamalarni shu bot ichida boshqarishing mumkin.",
        reply_markup=main_keyboard(),
    )


async def settings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.effective_message.reply_text("Sozlamalar faqat bot egasi uchun.")
        return
    await update.effective_message.reply_text(settings_text(), reply_markup=main_keyboard())


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "/start — bosh menyu\n/settings — sozlamalar\n/status — holat\n"
        "/ask savol — AI dan so‘rash\n/clear — suhbat xotirasini tozalash\n\n"
        "Auto-javob yoqilganida botga yuborilgan oddiy xabarlarga Kimi javob beradi."
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(settings_text())


async def clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    state["history"].pop(chat_id, None)
    await update.effective_message.reply_text("🧹 Shu suhbat xotirasi tozalandi.")


async def ask(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt = " ".join(context.args).strip()
    if not prompt:
        await update.effective_message.reply_text("Foydalanish: /ask savolingiz")
        return
    await answer_with_kimi(update, prompt)


async def answer_with_kimi(update: Update, prompt: str):
    if not state["ai_enabled"]:
        await update.effective_message.reply_text("AI hozir o‘chiq. /settings orqali yoqish mumkin.")
        return
    if not KIMI_API_KEY:
        await update.effective_message.reply_text(
            "Kimi API kaliti hali sozlanmagan. Render → Environment bo‘limiga KIMI_API_KEY qo‘sh."
        )
        return

    chat_id = update.effective_chat.id
    history = state["history"].setdefault(chat_id, [])
    messages = [
        {"role": "system", "content": (
            "Sen ISAMU nomli foydali Telegram AI yordamchisisan. "
            "Foydalanuvchi qaysi tilda yozsa, shu tilda javob ber. "
            + STYLES[state["style"]]
        )},
        *history[-12:],
        {"role": "user", "content": prompt},
    ]
    try:
        client = AsyncOpenAI(api_key=KIMI_API_KEY, base_url=KIMI_BASE_URL)
        result = await client.chat.completions.create(
            model=state["model"],
            messages=messages,
            temperature=0.7,
            max_tokens=1800,
        )
        reply = result.choices[0].message.content or "Javob bo‘sh qaytdi."
        history.extend([
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": reply},
        ])
        state["history"][chat_id] = history[-16:]
        await update.effective_message.reply_text(reply[:4000])
    except Exception:
        log.exception("Kimi request failed")
        await update.effective_message.reply_text(
            "Kimi so‘rovi bajarilmadi. API kaliti, model nomi va limitlarni tekshir."
        )


async def text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.effective_message
    if not message or not message.text:
        return
    if not state["auto_reply"]:
        await message.reply_text("Auto-javob o‘chiq. Savol berish uchun /ask matn yoz.")
        return
    await answer_with_kimi(update, message.text)


async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_admin(update):
        await query.edit_message_text("Bu sozlamalarni faqat bot egasi boshqara oladi.")
        return

    data = query.data
    if data == "toggle_ai":
        state["ai_enabled"] = not state["ai_enabled"]
    elif data == "toggle_auto":
        state["auto_reply"] = not state["auto_reply"]
    elif data == "models":
        buttons = [[InlineKeyboardButton(m, callback_data="model:" + m)] for m in MODELS]
        buttons.append([InlineKeyboardButton("⬅️ Orqaga", callback_data="back")])
        await query.edit_message_text("Kimi modelini tanla:", reply_markup=InlineKeyboardMarkup(buttons))
        return
    elif data.startswith("model:"):
        state["model"] = data.split(":", 1)[1]
    elif data == "style":
        order = list(STYLES)
        state["style"] = order[(order.index(state["style"]) + 1) % len(order)]
    elif data == "clear_memory":
        state["history"].clear()
    elif data == "status":
        await query.edit_message_text(settings_text(), reply_markup=main_keyboard())
        return
    elif data == "back":
        pass

    await query.edit_message_text(settings_text(), reply_markup=main_keyboard())


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/health"):
            self.send_response(404)
            self.end_headers()
            return
        body = b"ISAMU Kimi Telegram bot is running"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        return


def start_health_server():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), HealthHandler)
    Thread(target=server.serve_forever, daemon=True).start()


async def main():
    start_health_server()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("settings", settings))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("clear", clear))
    app.add_handler(CommandHandler("ask", ask))
    app.add_handler(CallbackQueryHandler(callbacks))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_message))
    log.info("ISAMU Kimi Telegram bot started")
    await app.initialize()
    await app.start()
    await app.updater.start_polling(drop_pending_updates=True)
    try:
        await asyncio.Event().wait()
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
