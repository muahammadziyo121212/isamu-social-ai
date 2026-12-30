import asyncio
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                    level=os.getenv("LOG_LEVEL", "INFO"))
log = logging.getLogger("isamu-social-ai")
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
AI_MODEL = os.getenv("AI_MODEL", "gpt-4.1-mini")
PORT = int(os.getenv("PORT", "10000"))
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://isamu-social-ai.onrender.com/app")
APP_FILE = Path(__file__).parent / "static" / "index.html"

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is required")

async def generate_ai(prompt: str, api_key: str) -> str:
    from openai import AsyncOpenAI
    client = AsyncOpenAI(api_key=api_key)
    response = await client.responses.create(
        model=AI_MODEL,
        instructions=("You are ISAMU SOCIAL AI, a concise social-media content assistant. "
                       "Reply in the same language as the user. Never claim to publish content "
                       "or perform external actions unless an integration confirms it."),
        input=prompt,
        max_output_tokens=700,
    )
    return response.output_text.strip()

class HealthHandler(BaseHTTPRequestHandler):
    def _send(self, status, payload, content_type="application/json; charset=utf-8"):
        body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/health"):
            self._send(200, b"ISAMU SOCIAL AI is running", "text/plain; charset=utf-8")
        elif self.path in ("/app", "/app/"):
            try:
                self._send(200, APP_FILE.read_bytes(), "text/html; charset=utf-8")
            except OSError:
                self._send(503, {"error": "Mini App fayli topilmadi"})
        elif self.path in ("/dm", "/dm/", "/dm_auto_reply.html"):
            try:
                dm_file = Path(__file__).parent / "static" / "dm_auto_reply.html"
                self._send(200, dm_file.read_bytes(), "text/html; charset=utf-8")
            except OSError:
                self._send(503, {"error": "DM Auto Reply sahifasi topilmadi"})
        elif self.path in ("/connect", "/connect/"):
            try:
                connect_file = Path(__file__).parent / "static" / "connections.html"
                self._send(200, connect_file.read_bytes(), "text/html; charset=utf-8")
            except OSError:
                self._send(503, {"error": "Ulanishlar sahifasi topilmadi"})
        elif self.path in ("/instagram", "/instagram/"):
            try:
                studio_file = Path(__file__).parent / "static" / "instagram_studio.html"
                self._send(200, studio_file.read_bytes(), "text/html; charset=utf-8")
            except OSError:
                self._send(503, {"error": "Instagram Studio sahifasi topilmadi"})
        elif self.path in ("/telegram", "/telegram/"):
            try:
                studio_file = Path(__file__).parent / "static" / "telegram_studio.html"
                self._send(200, studio_file.read_bytes(), "text/html; charset=utf-8")
            except OSError:
                self._send(503, {"error": "Telegram Studio sahifasi topilmadi"})
        else:
            self._send(404, {"error": "Not found"})

    def do_POST(self):
        if self.path == "/api/telegram/connect/start":
            try:
                length = min(int(self.headers.get("Content-Length", "0")), 10000)
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                api_id = str(data.get("api_id", "")).strip()
                api_hash = str(data.get("api_hash", "")).strip()
                phone = str(data.get("phone", "")).strip()
                if not api_id.isdigit() or len(api_hash) < 20 or not phone.startswith("+"):
                    self._send(400, {"error": "API ID, API Hash yoki telefon raqami formati noto‘g‘ri."})
                    return
                # Do not persist or log credentials; full MTProto login is not configured yet.
                self._send(501, {"message": "Forma serverga yetib keldi, lekin haqiqiy Telegram login hali yoqilmagan. OTP/2FA va shifrlangan sessiya saqlash qo‘shilgach akkaunt ulanadi. Maxfiy ma’lumotlar saqlanmadi."})
            except Exception:
                self._send(400, {"error": "So‘rovni o‘qib bo‘lmadi."})
            return
        if self.path != "/api/ai":
            self._send(404, {"error": "Not found"})
            return
        try:
            length = min(int(self.headers.get("Content-Length", "0")), 20000)
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            prompt = str(data.get("prompt", "")).strip()
            key = str(data.get("api_key", "")).strip()
            if not prompt or len(prompt) > 6000:
                self._send(400, {"error": "Xabar bo‘sh yoki juda uzun."})
                return
            if not key:
                self._send(400, {"error": "API key kiriting."})
                return
            answer = asyncio.run(generate_ai(prompt, key))
            self._send(200, {"answer": answer})
        except Exception:
            log.exception("AI request failed")
            self._send(502, {"error": "AI so‘rovi bajarilmadi. API key yoki model sozlamasini tekshiring."})

    def log_message(self, fmt, *args):
        # Avoid logging request bodies or credentials.
        log.info("%s - %s", self.address_string(), fmt % args)

def start_http_server():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), HealthHandler)
    Thread(target=server.serve_forever, daemon=True).start()
    log.info("HTTP server listening on port %s", PORT)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    name = user.first_name if user else "do‘st"
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton(
        "✦ ISAMU Web Appni ochish", web_app=WebAppInfo(url=WEBAPP_URL))]])
    await update.effective_message.reply_text(
        f"Salom, {name}! ✨\n\nISAMU SOCIAL AI boshqaruv paneliga xush kelibsiz.",
        reply_markup=keyboard)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "ISAMU SOCIAL AI\n\n/Web App — ilovani ochish\n/start — botni boshlash\n"
        "AI chat uchun Mini App ichida API key kiriting.")

async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text("Bot faol. Mini App ichida AI API key bilan ishlaydi.")

async def answer_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_message and update.effective_message.text:
        await update.effective_message.reply_text(
            "AI chat va post vositalari uchun pastdagi Web App tugmasini bosing.")

async def web_app_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # The Mini App handles AI requests directly through the HTTPS backend endpoint.
    await update.effective_message.reply_text("Xabar qabul qilindi. AI chatni Mini App ichida davom ettiring.")

async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id if update.effective_user else 0
    if not ADMIN_ID or uid != ADMIN_ID:
        await update.effective_message.reply_text("Bu buyruq faqat admin uchun.")
        return
    await update.effective_message.reply_text("ISAMU SOCIAL AI admin paneli: bot faol.")

async def main():
    start_http_server()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, web_app_data))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer_message))
    await app.initialize()
    await app.start()
    if app.updater is None:
        raise RuntimeError("Telegram updater is unavailable")
    await app.updater.start_polling(drop_pending_updates=True)
    log.info("ISAMU SOCIAL AI bot started")
    try:
        await asyncio.Event().wait()
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
