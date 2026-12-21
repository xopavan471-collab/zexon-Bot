import threading
from flask import Flask
import os

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is Alive!"

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

threading.Thread(target=run_flask, daemon=True).start()

# =====================================
# 👇 YAHAN APNA DETAIL DALO BHAI 👇
# =====================================
BOT_TOKEN = "9034120833:AAGunGxwXM5epRB4aadEkcPrMN9K9MYZzCw"
BOT_USERNAME = "@Pinterest_Savex_Bot"
OWNER_ID = 8562470788
OWNER_USERNAME = "@zexon_x"
CHANNEL_USERNAME = "@zexon_Bot_updates"
CHANNEL_LINK = "https://t.me/zexon_Bot_updates"
# =====================================

import re, json, os, requests, telebot
from telebot import types
from bs4 import BeautifulSoup
from datetime import datetime

bot = telebot.TeleBot(BOT_TOKEN)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"}
FOOTER = f"\n<blockquote>𝚃ʜᴇ 𝙿ᴏᴡᴇʀᴇᴅ : {BOT_USERNAME}</blockquote>"

# ---------- COLOUR WALA JUGAAD - PELLA KE LIYE ----------
def send_colour_msg(chat_id, text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    keyboard = {
        "inline_keyboard": [
            [{"text": "ᴜᴘᴅᴀᴛᴇꜱ ☼", "url": CHANNEL_LINK, "style": "success"}],
            [
                {"text": "ᴅᴇᴠᴇʟᴏᴘᴇʀ ♙", "url": f"https://t.me/{OWNER_USERNAME.replace('@','')}", "style": "primary"},
                {"text": "ꜱʜᴀʀᴇ ⎆", "switch_inline_query": "This is pinterest Downloader Bot", "style": "primary"}
            ],
            [{"text": "ᴄʟᴏꜱᴇ", "callback_data": "close_msg", "style": "danger"}]
        ]
    }
    requests.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "HTML", "reply_markup": keyboard})

def send_join_colour_msg(chat_id, text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    keyboard = {
        "inline_keyboard": [
            [{"text": "ᴜᴘᴅᴀᴛᴇꜱ ☼", "url": CHANNEL_LINK, "style": "primary"}],
            [{"text": "ᴄʟɪᴄᴋ ᴠᴇʀɪꜰʏ ✓", "callback_data": "check_join", "style": "success"}],
            [{"text": "ᴄʟᴏꜱᴇ", "callback_data": "close_msg", "style": "danger"}]
        ]
    }
    requests.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "HTML", "reply_markup": keyboard})

def send_format_colour_msg(chat_id, text, reply_to_id=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "ᴠɪᴅᴇᴏ", "callback_data": "get_video", "style": "success"},
                {"text": "ᴘʜᴏᴛᴏ", "callback_data": "get_photo", "style": "primary"}
            ],
            [{"text": "ᴄʟᴏꜱᴇ", "callback_data": "close_msg", "style": "danger"}]
        ]
    }
    data = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "reply_markup": keyboard}
    if reply_to_id:
        data["reply_to_message_id"] = reply_to_id
    requests.post(url, json=data)

# ---------- USER INFO SYSTEM ----------
USERS_FILE = "users.json"
def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r") as f: return json.load(f)
        except: return {}
    return {}
def save_user(user):
    users = load_users()
    uid = str(user.id)
    if uid not in users:
        users[uid] = {
            "id": user.id,
            "name": user.first_name,
            "username": f"@{user.username}" if user.username else "No username",
            "first_seen": datetime.now().strftime("%d-%m-%Y %I:%M %p"),
            "count": 1
        }
    else:
        users[uid]["count"] += 1
        users[uid]["name"] = user.first_name
    with open(USERS_FILE, "w") as f: json.dump(users, f, indent=2)
    return users[uid]

# ---------- CHANNEL JOIN CHECK ----------
def is_joined(user_id):
    try:
        member = bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return True

def join_keyboard():
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("ᴜᴘᴅᴀᴛᴇꜱ ☼", url=CHANNEL_LINK))
    kb.add(types.InlineKeyboardButton("ᴄʟɪᴄᴋ ᴠᴇʀɪꜰʏ ✓", callback_data="check_join"))
    kb.add(types.InlineKeyboardButton("ᴄʟᴏꜱᴇ", callback_data="close_msg"))
    return kb

# ---------- PINTEREST LOGIC ----------
def extract_url(text):
    m = re.search(r"(https?://[^\s]+)", text)
    return m.group(1) if m else None

def clean_image_url(url):
    if not url: return url
    url = re.sub(r"/236x/", "/736x/", url)
    url = re.sub(r"/474x/", "/474x/", url)
    return url

def get_media(pinterest_url):
    try:
        r = requests.get(pinterest_url, headers=HEADERS, allow_redirects=True, timeout=25)
        final_url = r.url
        soup = BeautifulSoup(r.text, "html.parser")
    except: return None, None
    video_url = None
    image_url = None
    try:
        script = soup.find("script", {"id": "__PWS_DATA__"})
        if script and script.string:
            data = json.loads(script.string)
            pins = data["props"]["initialReduxState"]["pins"]
            pin = pins[next(iter(pins))]
            videos = pin.get("videos", {}).get("video_list", {})
            for k in ["V_720P", "V_1080P", "V_480P", "V_360P", "V_EXP7", "V_EXP4"]:
                if k in videos and videos[k].get("url"):
                    video_url = videos[k]["url"]; break
            if not video_url:
                try:
                    blocks = pin.get("story_pin_data", {}).get("pages", [{}])[0].get("blocks", [{}])
                    for b in blocks:
                        v = b.get("video", {}).get("video_list", {})
                        for k in ["V_720P", "V_EXP7"]:
                            if k in v: video_url = v[k]["url"]; break
                except: pass
            image_url = pin.get("images", {}).get("orig", {}).get("url")
    except Exception as e: print("PWS fail", e)
    if video_url:
        if not image_url:
            og = soup.find("meta", property="og:image")
            image_url = og.get("content") if og else None
        return clean_image_url(image_url), video_url
    try:
        import yt_dlp
        ydl_opts = {"quiet": True, "no_warnings": True, "skip_download": True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(final_url, download=False)
            if "entries" in info and info["entries"]: info = info["entries"][0]
            if info.get("is_live") is False or info.get("formats"):
                formats = [f for f in info.get("formats", []) if f.get("vcodec") != "none"]
                if formats:
                    best = max(formats, key=lambda f: f.get("height", 0) or 0)
                    if best.get("url"): video_url = best["url"]
            if not video_url:
                image_url = info.get("thumbnail") or image_url
            else:
                image_url = info.get("thumbnail") or image_url
            if video_url or image_url:
                return clean_image_url(image_url), video_url
    except Exception as e: print("yt-dlp fail", e)
    og_v = soup.find("meta", property="og:video")
    og_i = soup.find("meta", property="og:image")
    if og_v: video_url = og_v.get("content")
    if og_i: image_url = og_i.get("content")
    return clean_image_url(image_url), video_url

temp_store = {}

# ---------- START ----------
@bot.message_handler(commands=['start', 'help'])
def start(message):
    save_user(message.from_user)
    if not is_joined(message.chat.id):
        send_join_colour_msg(message.chat.id, f"ᴘʟᴇᴀꜱᴇ ꜰɪʀꜱᴛ ᴊᴏɪɴ ᴍʏ ᴜᴘᴅᴀᴛᴇ ᴄʜᴀɴɴᴇʟ ᴛʜᴇɴ ᴄʟɪᴄᴋ ᴠᴇʀɪꜰʏ ᴛᴏ ᴄᴏɴᴛɪɴᴜᴇ ⚠️")
        return
    text = (
        f"<b>𝚆ᴇʟᴄᴏᴍᴇ, {message.from_user.first_name}</b>\n\n"
        f"<blockquote><b>ᴛʜᴇ ᴘɪɴᴛᴇʀᴇꜱᴛ ɪᴍᴀɢᴇ ᴅᴏᴡɴʟᴏᴀᴅᴇʀ ʙᴏᴛ ⚘</b></blockquote>\n"
        f"<blockquote>ᴡᴇ ᴄᴀɴ ᴅᴏᴡɴʟᴏᴀᴅ ᴘɪɴᴛᴇʀᴇꜱᴛ ᴘʜᴏᴛᴏ ᴀɴᴅ ᴠɪᴅᴇᴏ ɪɴꜱᴛᴀɴᴛʟʏ ᴀɴᴅ ɴᴏᴡ ʏᴏᴜ ᴄᴀɴ ᴊᴜꜱᴛ ꜱᴇɴᴅ ᴍᴇ ᴘɪɴᴛᴇʀᴇꜱᴛ ʟɪɴᴋ ᴛʜᴇɴ ᴡᴇ ꜱᴇɴᴅ ʏᴏᴜ ᴛᴡᴏ ᴏᴘᴛɪᴏɴ ᴀɴᴅ ᴡʜᴇɴ ʏᴏᴜ ꜱᴇʟᴇᴄᴛ ᴏᴘᴛɪᴏɴ ᴛʜᴇɴ ᴡᴇ ꜱᴛᴀʀᴛɪɴɢ ᴅᴏᴡɴʟᴏᴀᴅ ꜰʀᴏᴍ ʏᴏᴜʀ ᴅᴏᴡɴʟᴏᴀᴅ ꜰᴏʀᴍᴀᴛ ᴀɴᴅ ꜱᴇɴᴅ ʏᴏᴜ ᴘʜᴏᴛᴏꜱ ᴠɪᴅᴇᴏꜱ ꜰᴀꜱᴛ ꜱᴇᴄᴜʀᴇ ɪɴꜱᴛᴀɴᴛʟʏ.</blockquote>\n"
        f"<blockquote><b>ɪꜰ ʏᴏᴜ ᴡᴀɴᴛ ᴛᴏ ᴅᴏᴡɴʟᴏᴀᴅ ᴘɪɴᴛᴇʀᴇꜱᴛ ᴘʜᴏᴛᴏ ᴊᴜꜱᴛ ꜱᴇɴᴅ ᴍᴇ ᴘɪɴᴛᴇʀᴇꜱᴛ ʟɪɴᴋ ☍</b></blockquote>\n"
    )
    send_colour_msg(message.chat.id, text)

@bot.callback_query_handler(func=lambda c: c.data == "close_msg")
def close_msg(call):
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        bot.answer_callback_query(call.id, "Already closed")
        return
    bot.answer_callback_query(call.id, "𝗖𝗹𝗼𝘀𝗲𝗱 ✅")

@bot.callback_query_handler(func=lambda c: c.data == "check_join")
def check_join(call):
    if is_joined(call.from_user.id):
        bot.answer_callback_query(call.id, "ᴛʜᴀɴᴋ ʏᴏᴜ ꜱᴏ ᴍᴜᴄʜ ᴀɴᴅ ɴᴏᴡ ʏᴏᴜ ᴄᴀɴ ᴄᴏɴᴛɪɴᴜᴇ ☻")
        bot.delete_message(call.message.chat.id, call.message.message_id)
        start(call.message)
    else:
        bot.answer_callback_query(call.id, "ᴅᴇᴀʀ ᴘᴀʜʟᴇ ᴄʜᴀɴɴᴇʟ ᴊᴏɪɴ ᴋᴀʀɴᴇ ᴋᴀ ᴋᴀꜱᴛ ᴋᴀʀᴇ ❌", show_alert=True)

@bot.message_handler(commands=['users', 'stats'])
def users_cmd(message):
    if message.from_user.id != OWNER_ID:
        bot.reply_to(message, "ᴛʜɪꜱ ᴄᴏᴍᴍᴀɴᴅ ᴏɴʟʏ ꜰᴏʀ ᴏᴡɴᴇʀ 😎")
        return
    users = load_users()
    text = f"👥 **Total Users: {len(users)}**\n\n"
    for u in list(users.values())[-20:]:
        text += f"• {u['name']} ({u['username']}) - ID: `{u['id']}`\n  Aaya: {u['first_seen']} | Use: {u['count']} baar\n"
    bot.reply_to(message, text, parse_mode="Markdown")

@bot.message_handler(func=lambda m: True)
def handle(message):
    save_user(message.from_user)
    if not is_joined(message.chat.id):
        send_join_colour_msg(message.chat.id, "ᴅᴇᴀʀ ᴘᴀʜʟᴇ ᴄʜᴀɴɴᴇʟ ᴊᴏɪɴ ᴋᴀʀɴᴇ ᴋᴀ ᴋᴀꜱᴛ ᴋᴀʀᴇ ⚠️")
        return
    url = extract_url(message.text or "")
    if not url or ("pinterest" not in url and "pin.it" not in url):
        bot.reply_to(message, "ᴛʜɪꜱ ɪꜱ ɴᴏᴛ ᴘɪɴᴛᴇʀᴇꜱᴛ ʟɪɴᴋ ᴏᴋ ❌")
        return
    temp_store[str(message.chat.id)] = url
    send_format_colour_msg(message.chat.id, "<blockquote>ᴘʟᴇᴀꜱᴇ ꜱᴇʟᴇᴄᴛ ʏᴏᴜʀ ᴅᴏᴡɴʟᴏᴀᴅ ꜰᴏʀᴍᴀᴛ ⛭</blockquote>\n", reply_to_id=message.message_id)

@bot.callback_query_handler(func=lambda c: c.data in ["get_video", "get_photo"])
def send_selected(call):
    chat_id = call.message.chat.id
    url = temp_store.get(str(chat_id))
    if not url:
        bot.answer_callback_query(call.id, "Link Expired try again", show_alert=True)
        return
    want_video = call.data == "get_video"
    bot.answer_callback_query(call.id, "Downloading...⏳")
    bot.edit_message_text("Downloading...⏳", chat_id, call.message.message_id)
    bot.send_chat_action(chat_id, "upload_video" if want_video else "upload_photo")
    image_url, video_url = get_media(url)
    try:
        if want_video:
            if video_url:
                try:
                    bot.send_video(chat_id, video_url, caption=FOOTER, parse_mode="HTML")
                except:
                    data = requests.get(video_url, headers=HEADERS, timeout=60).content
                    bot.send_video(chat_id, data, caption=FOOTER, parse_mode="HTML")
            elif image_url:
                bot.send_message(chat_id, "ᴛʜɪꜱ ʟɪɴᴋ ɪꜱ ᴘʀɪᴠᴀᴛᴇ ᴀɴᴅ ɴᴏᴛ ᴀᴠᴀɪʟᴀʙʟᴇ ᴠɪᴅᴇᴏ ⚠️")
            else:
                bot.send_message(chat_id, "ꜱᴏʀʀʏ ɴᴏᴛ ᴀɴʏ ꜰᴏᴜɴᴅ 😔")
        else:
            if image_url:
                try:
                    bot.send_photo(chat_id, image_url, caption=FOOTER, parse_mode="HTML")
                except:
                    data = requests.get(image_url, headers=HEADERS, timeout=60).content
                    bot.send_photo(chat_id, data, caption=FOOTER, parse_mode="HTML")
            elif video_url:
                bot.send_message(chat_id, "ᴛʜɪꜱ ʟɪɴᴋ ɪꜱ ᴘʀɪᴠᴀᴛᴇ ᴀɴᴅ ɴᴏᴛ ᴀᴠᴀɪʟᴀʙʟᴇ ᴠɪᴅᴇᴏ ⚠️")
            else:
                bot.send_message(chat_id, "ꜱᴏʀʀʏ ɴᴏᴛ ᴀɴʏ ꜰᴏᴜɴᴅ 😔")
        try:
            bot.delete_message(chat_id, call.message.message_id)
        except: pass
    except Exception as e:
        print(e)
        bot.send_message(chat_id, "ᴘʟᴇᴀꜱᴇ ᴅᴏᴡɴʟᴏᴀᴅ ᴜɴꜱᴜᴄᴄᴇꜱꜱ ᴛʀʏ ᴀɢᴀɪɴ.")

print("Final Dulhan Bot chal gaya... 👰‍♀️✨")
bot.infinity_polling()
