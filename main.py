import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

BOT_TOKEN = "8975821926:AAHT9o1zKveOewvGdynjdea1hpa5ulDMwQ0"

# Combined Welcome + User Info Text Generator
async def build_combined_post(user, context):
    username_text = f"@{user.username}" if user.username else "None"
    last_name_text = user.last_name if user.last_name else "None"

    # Yahi se profile photo ki ginti niklegi
    try:
        photos = await context.bot.get_user_profile_photos(user.id)
        photo_count = photos.total_count
    except:
        photo_count = 0

    welcome_section = (
        f"<b>𝐇ɪ, {user.first_name} ✨</b>\n\n"
        "<blockquote><b>ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ᴜꜱᴇʀ ɪɴꜰᴏʀᴍᴀᴛɪᴏɴ ʙᴏᴛ</b></blockquote>\n"
        "<blockquote><b><i>ᴅᴇᴀʀ, ɪ ᴀᴍ ᴘʀᴏᴠɪᴅᴇ ʏᴏᴜʀ ᴀᴄᴄᴏᴜɴᴛ ᴀʟʟ ɪɴꜰᴏʀᴍᴀᴛɪᴏɴ ᴅᴇᴛᴀɪʟꜱ, ʏᴏᴜ ᴄᴀɴ ꜱᴇᴇ ʜᴇʀᴇ ᴀɴᴅ ɢᴇᴛ ʏᴏᴜʀ ᴀᴄᴄᴏᴜɴᴛ ᴜꜱᴇʀ ɪᴅ ꜱᴇᴄᴜʀᴇ ᴡɪᴛʜ ᴍᴏʀᴇ ᴅᴇᴛᴀɪʟ ɪɴꜱᴛᴀɴᴛʟʏ</i></b></blockquote>"
    )

    info_section = (
        f"➻ <b><u>ʜᴇʀᴇ ʏᴏᴜʀ ᴀʙᴏᴜᴛ ɪɴꜰᴏʀᴍᴀᴛɪᴏɴ :</u></b>\n\n───────────────────\n"
        f"๏ <b>ꜰɪʀꜱᴛ ɴᴀᴍᴇ :</b> {user.first_name}\n"
        f"๏ <b>ʟᴀꜱᴛ ɴᴀᴍᴇ :</b> {last_name_text}\n"
        f"๏ <b>ᴜꜱᴇʀ ɪᴅ :</b> <code>{user.id}</code>\n"
        f"๏ <b>ᴜꜱᴇʀɴᴀᴍᴇ :</b> {username_text}\n"
        f"๏ <b>ʟᴀɴɢᴜᴀɢᴇ :</b> <code>{user.language_code or 'en'}</code>\n"
        f"๏ <b>ᴘʀᴏꜰɪʟᴇ ᴘʜᴏᴛᴏ :</b> {photo_count}\n───────────────────\n"
        f"<b><blockquote>𝐏ᴏᴡᴇʀᴇᴅ ʙʏ : @zexon_Bot_updates</blockquote></b>"
    )

    return f"{welcome_section}\n\n{info_section}"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat_id = update.effective_chat.id
    await context.bot.send_chat_action(chat_id=chat_id, action="typing")
    full_post = await build_combined_post(user, context)
    await update.message.reply_html(full_post)

async def user_info_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
    else:
        target_user = update.effective_user

    chat_id = update.effective_chat.id
    await context.bot.send_chat_action(chat_id=chat_id, action="typing")
    full_post = await build_combined_post(target_user, context)
    await update.message.reply_html(full_post)

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("info", user_info_command))
    app.add_handler(CommandHandler("id", user_info_command))
    app.add_handler(CommandHandler("user", user_info_command))
    app.add_handler(MessageHandler(filters.FORWARDED, user_info_command))
    print("⚡ User Info Bot is running successfully...")
    app.run_polling()

if __name__ == "__main__":
    main()
