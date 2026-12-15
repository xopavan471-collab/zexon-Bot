import asyncio
# Python 3.13 ke liye purane mega.py ka fix
if not hasattr(asyncio, 'coroutine'):
    asyncio.coroutine = lambda f: f

import os
import logging
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
import yt_dlp
from mega import Mega

# Apna Bot Token yaha daal de
BOT_TOKEN = "9207675055:AAHz5-IKUSRhArSbhTleOkckAlvjTNsrEZc"

logging.basicConfig(level=logging.INFO)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome bhai!\n\n"
        "Mujhe bas link bhejo:\n"
        "📁 Mega.nz link - File download kar dunga\n"
        "📌 Pinterest link - Photo/Video download kar dunga"
    )

async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    msg = await update.message.reply_text("⏳ Download ho raha hai bhai, thoda ruk ja...")

    try:
        # --- MEGA.NZ ---
        if "mega.nz" in text:
            mega = Mega()
            # Bina login ke public link download ke liye
            m = mega.login()  # anonymous login
            file = m.download_url(text)
            await update.message.reply_document(document=open(file, 'rb'), caption="✅ Mega file ho gayi download!")
            os.remove(file)

        # --- PINTEREST ---
        elif "pinterest." in text or "pin.it" in text:
            ydl_opts = {
                'outtmpl': 'downloads/%(title)s.%(ext)s',
                'format': 'best',
                'quiet': True,
            }
            os.makedirs("downloads", exist_ok=True)
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(text, download=True)
                filename = ydl.prepare_filename(info)
            
            if filename.endswith(('.mp4', '.mov')):
                await update.message.reply_video(video=open(filename, 'rb'), caption="✅ Pinterest video ho gaya!")
            else:
                await update.message.reply_photo(photo=open(filename, 'rb'), caption="✅ Pinterest photo ho gaya!")
            os.remove(filename)

        else:
            await msg.edit_text("❌ Bhai ye link samajh nahi aaya. Sirf Mega ya Pinterest ka link bhejo.")

        await msg.delete()

    except Exception as e:
        print(e)
        await msg.edit_text("❌ Bhai download me error aa gaya. Link sahi hai na? Dobara try kar.")

if __name__ == '__main__':
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    print("Bot chal gaya bhai...")
    app.run_polling()
