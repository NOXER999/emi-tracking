
import os
import re
import html
import logging
import requests

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

# ================= CONFIG =================

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")

IMEI_API_KEY = os.getenv(
    "IMEI_API_KEY",
    "YOUR_IMEI_API_KEY"
)

IMEI_API_URL = "https://dash.imei.info/api/check/0/"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ACS_TONMOY")


# ================= API FUNCTION =================

def check_imei(imei):

    try:
        response = requests.get(
            IMEI_API_URL,
            params={
                "imei": imei,
                "API_KEY": IMEI_API_KEY
            },
            headers={
                "User-Agent": "okhttp/4.9.2",
                "Accept": "application/json"
            },
            timeout=25
        )

        response.raise_for_status()

        data = response.json()

        if not data or "result" not in data:
            return None

        result = data["result"]

        if "header" not in result:
            return None

        return result

    except requests.RequestException as error:
        logger.error("API Error: %s", error)
        return None

    except ValueError:
        logger.error("Invalid JSON response")
        return None


# ================= START COMMAND =================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    name = html.escape(
        update.effective_user.first_name or "User"
    )

    message = f"""
☠️ <b>ACS TONMOY IMEI CHECKER</b>

Welcome, {name}!

📱 IMEI Information Checker

<b>Command:</b>

/imei 123456789012345

You can also send a 15-digit IMEI directly.

⚡ POWERED BY ACS TONMOY
"""

    await update.message.reply_text(
        message,
        parse_mode="HTML"
    )


# ================= IMEI PROCESS =================

async def process_imei(update, imei):

    if not re.fullmatch(r"\d{15}", imei):

        await update.message.reply_text(
            "❌ Invalid IMEI!\nEnter a valid 15-digit IMEI."
        )
        return

    loading = await update.message.reply_text(
        "🔍 Checking IMEI...\nPlease wait!"
    )

    data = check_imei(imei)

    if not data:

        await loading.edit_text(
            "❌ API ERROR\nUnable to retrieve IMEI information."
        )
        return

    header = data.get("header", {})
    items = data.get("items", [])

    message = (
        "╭━━━〔 ☠️ ACS TONMOY 〕━━━╮\n\n"
        "📱 <b>IMEI INFORMATION</b>\n\n"
        f"🔢 IMEI: <code>{html.escape(str(header.get('imei', imei)))}</code>\n"
        f"🏷️ BRAND: {html.escape(str(header.get('brand', 'N/A')))}\n"
        f"📲 MODEL: {html.escape(str(header.get('model', 'N/A')))}\n\n"
    )

    for item in items:

        if item.get("role") != "item":
            continue

        title = item.get("title", "")
        value = item.get("content", "")

        if not title or value is None or value == "":
            continue

        if value == "True":
            value = "Yes"

        elif value == "False":
            value = "No"

        message += (
            f"▪️ <b>{html.escape(str(title))}:</b> "
            f"{html.escape(str(value))}\n"
        )

    message += (
        "\n━━━━━━━━━━━━━━━━\n"
        "⚡ <b>POWERED BY ACS TONMOY</b>\n"
        "╰━━━━━━━━━━━━━━━━╯"
    )

    await loading.delete()

    photo = header.get("photo")

    if photo and photo.startswith(("https://", "http://")):

        try:
            await update.message.reply_photo(
                photo=photo,
                caption=message[:1024],
                parse_mode="HTML"
            )

            if len(message) > 1024:
                await update.message.reply_text(
                    message[1024:],
                    parse_mode="HTML"
                )

            return

        except Exception as error:
            logger.warning("Photo unavailable: %s", error)

    # Telegram message maximum is 4096 characters
    await update.message.reply_text(
        message[:4000],
        parse_mode="HTML"
    )


# ================= IMEI COMMAND =================

async def imei_command(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not context.args:

        await update.message.reply_text(
            "Usage:\n/imei 123456789012345"
        )
        return

    await process_imei(update, context.args[0])


# ================= DIRECT IMEI =================

async def direct_imei(update: Update, context: ContextTypes.DEFAULT_TYPE):

    text = update.message.text.strip()

    if re.fullmatch(r"\d{15}", text):
        await process_imei(update, text)


# ================= MAIN =================

def main():

    if (
        not BOT_TOKEN or
        BOT_TOKEN == "9112074415:AAGFUAxKJXd4DALuCDakPOeWR4rHaDo3SNI" or
        not IMEI_API_KEY or
        IMEI_API_KEY == "f43f0d0c-27b0-408a-ab0d-585fabea6adf"
    ):
        raise RuntimeError("Please configure BOT_TOKEN and IMEI_API_KEY")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("imei", imei_command))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            direct_imei
        )
    )

    print("☠️ ACS TONMOY IMEI BOT IS RUNNING!")

    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
