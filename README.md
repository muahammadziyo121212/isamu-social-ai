# ISAMU SOCIAL AI

Telegram bot starter for the ISAMU SOCIAL AI project.

## Features
- Telegram commands: /start, /help, /status, /admin
- Optional AI replies through the OpenAI API
- Secrets are read from environment variables; no credentials belong in source control.

## Run locally
1. Create a virtual environment and install requirements:
   `pip install -r requirements.txt`
2. Set `BOT_TOKEN` and optionally `ADMIN_ID`, `OPENAI_API_KEY`, and `AI_MODEL`.
3. Run `python bot.py`.

## Deploy on Render
Create a **Background Worker** connected to this repository:
- Build command: `pip install -r requirements.txt`
- Start command: `python bot.py`
- Add environment variables:
  - `BOT_TOKEN` — Telegram bot token (secret)
  - `ADMIN_ID` — numeric Telegram user ID for admin commands
  - `OPENAI_API_KEY` — optional; enables AI replies
  - `AI_MODEL` — optional; defaults to `gpt-4.1-mini`

Do not commit tokens or API keys. If a token was shared in chat or another public place, revoke it in BotFather and use a fresh token.
