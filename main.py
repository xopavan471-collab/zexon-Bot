import asyncio
import gc
import json
import math
import mimetypes
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup
from pyrogram import Client, filters
from pyrogram.enums import ParseMode
from pyrogram.raw import types
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
import requests

# --- CONFIG ---
API_ID = 33208732
API_HASH = "28626a3063a8161fc374ce904093c4e0"
BOT_TOKEN = "9221587752:AAFjdUnvLV6Trqi5prPYyiBUlvAmEewajog"
TERABOX_COOKIE = "TERABOX_COOKIE"
ADMIN_ID = 8562470788

REQUIRED_CHANNEL = -1004334558910
CHANNEL_URL = "https://t.me/zexon_Bot_updates"

REACTION_EMOJIS = ["🎉", "🥺", "😅", "⚡", "😊", "🙏", "🔥", "😍", "😘", "😐", "😌", "😃", "😂", "😭", "🙃", "🤭", "🤨", "😈", "👻", "👍"]

TERABOX_HOSTS = (
    "terabox.com",
    "1024terabox.com",
    "teraboxapp.com",
    "teraboxlink.com",
    "freeterabox.com",
    "teraboxshare.com",
    "terabox.fun",
    "nephobox.com",
    "mirrobox.com",
    "momerybox.com",
    "tibibox.com",
)

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".webm", ".mov", ".avi", ".flv", ".3gp", ".m4v"}

USERS_FILE = "users.json"
executor = ThreadPoolExecutor(max_workers=2)

USER_RENAME_STATES = {}
USER_COOLDOWNS = {}

# --- FANCY NUMBERS ---
FANCY_DIGITS = {"0": "𝟶", "1": "𝟷", "2": "𝟸", "3": "𝟹", "4": "𝟺", "5": "𝟻", "6": "𝟼", "7": "𝟽", "8": "𝟾", "9": "𝟿"}


def fancy_num(s):
    s = str(s)
    out = ""
    for ch in s:
        out += FANCY_DIGITS.get(ch, ch)
    return out


def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r") as f:
                return set(json.load(f))
        except Exception:
            return set()
    return set()


def save_users(s):
    try:
        with open(USERS_FILE, "w") as f:
            json.dump(list(s), f)
    except Exception:
        pass


users_set = load_users()


def add_user(uid):
    if uid not in users_set:
        users_set.add(uid)
        save_users(users_set)


def get_random_emoji():
    return random.choice(REACTION_EMOJIS)


def human_readable_size(b):
    if not b:
        return "0 ᴍʙ"
    i = int(math.floor(math.log(b, 1024))) if b > 0 else 0
    p = math.pow(1024, i)
    return f"{round(b / p, 2)} ᴍʙ" if i <= 2 else f"{round(b / p, 2)} ɢʙ"


def get_progress_bar(p):
    t = 16
    if p >= 99.5:
        return "▣" * t
    c = int((p / 100) * t)
    c = min(max(c, 0), t - 1)
    return "▣" * c + "▢" * (t - c)


def format_eta(seconds):
    if seconds <= 0:
        return "0 s"
    return f"{int(seconds)} ꜱ"


def safe_remove(p):
    try:
        if p and os.path.exists(p):
            os.remove(p)
    except Exception:
        pass
    finally:
        gc.collect()


def is_video_file(file_name: str, mime_type: str | None = None) -> bool:
    ext = os.path.splitext(file_name)[1].lower()
    if ext in VIDEO_EXTENSIONS:
        return True
    guessed = mime_type or mimetypes.guess_type(file_name)[0] or ""
    return guessed.lower().startswith("video/")


async def check_join(client, user_id):
    try:
        member = await client.get_chat_member(REQUIRED_CHANNEL, user_id)
        if str(member.status) in [
            "ChatMemberStatus.MEMBER",
            "ChatMemberStatus.ADMINISTRATOR",
            "ChatMemberStatus.OWNER",
            "member",
            "administrator",
            "creator",
        ]:
            return True
        return False
    except Exception:
        return False


def get_join_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("Join channel 💠", url=CHANNEL_URL)],
        [InlineKeyboardButton("Click to verify ✅", callback_data="check_joined")],
    ])


def extract_mediafire_link(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    for _ in range(3):
        try:
            r = requests.get(url, headers=headers, timeout=30)
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, "html.parser")
                btn = soup.find("a", id="downloadButton") or soup.find("a", class_=re.compile("input|download", re.I))
                if btn and btn.get("href"):
                    dlink = btn["href"]
                    if dlink.startswith("//"):
                        dlink = "https:" + dlink
                    fname_div = soup.find("div", class_="filename")
                    fname = fname_div.text.strip() if fname_div else dlink.split("/")[-1].split("?")[0]
                    try:
                        h = requests.head(dlink, headers=headers, allow_redirects=True, timeout=20)
                        fsize = int(h.headers.get("content-length", 0))
                    except Exception:
                        fsize = 0
                    return dlink, fsize, fname
        except Exception:
            time.sleep(2)
    return None, None, None


def extract_devuploads_link(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    for _ in range(3):
        try:
            r = requests.get(url, headers=headers, timeout=30)
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, "html.parser")
                data = {}
                for input_tag in soup.find_all("input"):
                    if input_tag.get("name"):
                        data[input_tag.get("name")] = input_tag.get("value", "")
                post_r = requests.post(url, data=data, headers=headers, timeout=30)
                if post_r.status_code == 200:
                    post_soup = BeautifulSoup(post_r.text, "html.parser")
                    download_btn = post_soup.find("a", class_="download-btn") or post_soup.find("a", id="downloadbtn")
                    if download_btn and download_btn.get("href"):
                        dlink = download_btn["href"]
                        fname = dlink.split("/")[-1].split("?")[0]
                        try:
                            h = requests.head(dlink, headers=headers, allow_redirects=True, timeout=20)
                            fsize = int(h.headers.get("content-length", 0))
                        except Exception:
                            fsize = 0
                        return dlink, fsize, fname
        except Exception:
            time.sleep(2)
    return None, None, None


def is_terabox_url(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    host = (parsed.hostname or "").lower().removeprefix("www.")
    if parsed.scheme not in {"http", "https"} or not host:
        return False
    return any(host == h or host.endswith(f".{h}") for h in TERABOX_HOSTS)


def extract_terabox_surl(url: str) -> str | None:
    try:
        parsed = urlparse(url.strip())
        qs = parse_qs(parsed.query)
        if "surl" in qs and qs["surl"]:
            surl = qs["surl"][0].strip()
            return surl[1:] if surl.startswith("1") and len(surl) > 1 else surl
        match = re.search(r"/(?:s|sharing/embed|wap/share)/([A-Za-z0-9_-]+)", parsed.path)
        if match:
            code = match.group(1).strip()
            return code[1:] if code.startswith("1") and len(code) > 1 else code
    except Exception:
        pass
    return None


def extract_terabox_link(url: str):
    surl = extract_terabox_surl(url)
    if not surl:
        return None, None, None

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Referer": "https://www.terabox.com/",
    }
    if TERABOX_COOKIE:
        headers["Cookie"] = TERABOX_COOKIE.strip()

    endpoints = [
        f"https://www.terabox.com/share/list?app_id=250528&web=1&channel=dubox&clienttype=0&shorturl=1{surl}&root=1",
        f"https://1024terabox.com/share/list?app_id=250528&web=1&channel=dubox&clienttype=0&shorturl=1{surl}&root=1",
    ]

    for _ in range(2):
        for api_url in endpoints:
            try:
                resp = requests.get(api_url, headers=headers, timeout=25)
                if resp.status_code != 200:
                    continue
                data = resp.json()
                items = data.get("list") if isinstance(data, dict) else None
                if data.get("errno") == 0 and isinstance(items, list) and items:
                    item = items[0]
                    if str(item.get("isdir")) == "1":
                        return None, None, None
                    dlink = item.get("dlink")
                    if dlink:
                        fname = str(item.get("server_filename") or f"{surl}.bin")
                        fsize = int(item.get("size") or 0)
                        return str(dlink), fsize, fname
            except Exception:
                continue
        time.sleep(1.5)
    return None, None, None


app = Client("zexon_url_uploader_bot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)


# --- COOLDOWN HELPER - FANCY ---
async def start_cooldown_countdown(client, chat_id, user_id, reply_to_message_id=None):
    try:
        cool = await client.send_message(
            chat_id,
            f"<blockquote><b>ᴄᴏᴏʟᴅᴏᴡɴ ᴘʟᴇᴀꜱᴇ ᴡᴀɪᴛ {fancy_num('2 : 00')} ꜱᴇᴄᴏɴᴅ ᴛʜᴇɴ ꜱᴇɴᴅ ɴᴇxᴛ ʟɪɴᴋ ⚘</b></blockquote>",
            reply_to_message_id=reply_to_message_id,
        )
        for sec in range(120, -1, -1):
            mins = sec // 60
            secs = sec % 60
            fancy_time = fancy_num(f"{mins} : {secs:02d}")
            try:
                await cool.edit_text(
                    f"<blockquote><b>ᴄᴏᴏʟᴅᴏᴡɴ ᴘʟᴇᴀꜱᴇ ᴡᴀɪᴛ {fancy_time} ꜱᴇᴄᴏɴᴅ ᴛʜᴇɴ ꜱᴇɴᴅ ɴᴇxᴛ ʟɪɴᴋ ⚘</b></blockquote>"
                )
            except Exception:
                pass
            await asyncio.sleep(1)
        try:
            await cool.edit_text("ɴᴏᴡ ʏᴏᴜ ᴄᴀɴ ꜱᴇɴᴅ ᴍᴇ ʟɪɴᴋ ☍")
        except Exception:
            pass
    except Exception:
        pass


async def react_user_message(message):
    try:
        emoji = get_random_emoji()
        await app.send_reaction(chat_id=message.chat.id, message_id=message.id, emoji=types.ReactionEmoji(emoticon=emoji))
    except Exception:
        pass


@app.on_message(filters.command("start"))
async def start_cmd(client, message):
    add_user(message.from_user.id)
    await react_user_message(message)
    if not await check_join(client, message.from_user.id):
        await message.reply_text(
            "<b>ᴅᴇᴀʀ, ꜰɪʀꜱᴛ ᴊᴏɪɴ ᴍʏ ᴄʜᴀɴɴᴇʟ ᴛʜᴇɴ ᴄʟɪᴄᴋ ᴠᴇʀɪꜰʏ ʙᴜᴛᴛᴏɴ ᴛᴏ ᴄᴏɴᴛɪɴᴜᴇ 🔐</b>",
            reply_markup=get_join_keyboard(),
            parse_mode=ParseMode.HTML,
        )
        return
    welcome_text = (
        f"<b>𝐇ᴇʟʟᴏ <code>{message.from_user.first_name}</code></b>\n\n"
        "<blockquote><b>ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ᴜʀʟ ᴜᴘʟᴏᴀᴅᴇʀ ʙᴏᴛ ⚘</b></blockquote>\n"
        "<blockquote><i>ᴅᴇᴀʀ, ɪ ᴀᴍ ᴀʟᴍᴏꜱᴛ ᴜʀʟ ᴜᴘʟᴏᴀᴅᴇʀ ʙᴏᴛ ᴡᴇ ᴄᴀɴ ᴅᴏᴡɴʟᴏᴀᴅ ᴍᴇᴅɪᴀ ꜰɪʀᴇ, ᴛᴇʀᴀʙᴏx ʟɪɴᴋꜱ ᴀɴᴅ ᴍᴏʀᴇ, ꜱᴇɴᴅ ᴍᴇ ʟɪɴᴋ ᴀɴᴅ ɪ ᴡɪʟʟ ᴜᴘʟᴏᴀᴅ ᴛʜᴇ ꜰɪʟᴇ ꜱᴇᴄᴜʀᴇ ɪɴꜱᴛᴀɴᴛʟʏ.</i></blockquote>\n"
        "<blockquote><b>ᴘʟᴇᴀꜱᴇ ꜱʜᴀʀᴇ ᴀɴᴅ ɢɪᴠᴇ ꜱᴜᴘᴘᴏʀᴛ ༗</b></blockquote>"
    )
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("ᴜᴘᴅᴀᴛᴇꜱ ☼", url="https://t.me/zexon_Bot_updates")],
        [InlineKeyboardButton("ꜱᴜᴘᴘᴏʀᴛ ♳", url="https://t.me/zexon_music_Bot"), InlineKeyboardButton("ʜᴇʟᴩ ⚦", url="https://t.me/zexon_x")],
        [InlineKeyboardButton("ᴄʟᴏꜱᴇ", callback_data="bot_close")],
    ])
    await message.reply_text(welcome_text, reply_markup=kb, parse_mode=ParseMode.HTML)


@app.on_message(filters.command(["stats", "users_info", "status"]) & filters.user(ADMIN_ID))
async def stats_cmd(client, message):
    total_users = len(users_set)
    txt = (
        f"<blockquote><b>📊 MY users status</b></blockquote>\n\n"
        f"<b>Total Users:</b> <code>{total_users}</code>\n"
        f"<b>Active Tasks:</b> <code>{len(USER_RENAME_STATES)}</code>\n"
        f"<b>In Cooldown:</b> <code>{len(USER_COOLDOWNS)}</code>\n"
        f"<b>Storage File:</b> <code>{USERS_FILE}</code>\n"
        f"<b>Bot:</b> <code>Online ✅</code>"
    )
    await message.reply_text(txt, parse_mode=ParseMode.HTML)


@app.on_message(filters.command("broadcast") & filters.user(ADMIN_ID))
async def broadcast_cmd(client, message):
    if message.reply_to_message:
        b_text = message.reply_to_message
        use_reply = True
    else:
        if len(message.command) < 2:
            await message.reply_text("<b>Usage:</b> /broadcast Your message", parse_mode=ParseMode.HTML)
            return
        b_text = " ".join(message.command[1:])
        use_reply = False
    sts = await message.reply_text(f"<b>Broadcasting to {len(users_set)} users... ⏳</b>", parse_mode=ParseMode.HTML)
    ok = 0
    fail = 0
    for uid in users_set:
        try:
            if use_reply:
                await b_text.copy(uid)
            else:
                await client.send_message(uid, b_text, parse_mode=ParseMode.HTML)
            ok += 1
            await asyncio.sleep(0.2)
        except Exception:
            fail += 1
    await sts.edit_text(f"<b>Broadcast Done ✅</b>\nSuccess: <code>{ok}</code>\nFailed: <code>{fail}</code>", parse_mode=ParseMode.HTML)


@app.on_callback_query(filters.regex("check_joined"))
async def check_joined_cb(client, callback_query):
    uid = callback_query.from_user.id
    if await check_join(client, uid):
        try:
            await callback_query.message.delete()
        except Exception:
            pass
        await client.send_message(uid, "<b>ᴠᴇʀɪꜰɪᴇᴅ ɴᴏᴡ ᴄᴏɴᴛɪɴᴜᴇ 🎉</b>", parse_mode=ParseMode.HTML)
    else:
        await callback_query.answer(
            "𝚈𝙾𝚄 𝙰𝚁𝙴 𝙽𝙾𝚃 𝙹𝙾𝙸𝙽𝙴𝙳 𝙼𝚈 𝙲𝙷𝙰𝙽𝙽𝙴𝙻, 𝙵𝙸𝚁𝚂𝚃 𝙹𝙾𝙸𝙽 𝙲𝙷𝙰𝙽𝙽𝙴𝙻 𝚃𝙷𝙴𝙽 𝙲𝙻𝙸𝙲𝙺 𝚅𝙴𝚁𝙸𝙵𝙸𝙴𝙳 ❌",
            show_alert=True,
        )


@app.on_callback_query(filters.regex("bot_close"))
async def close_cb(client, callback_query):
    try:
        await callback_query.message.delete()
    except Exception:
        pass


@app.on_message(filters.text & ~filters.command(["start", "stats", "users_info", "status", "broadcast"]))
async def process(client, message):
    user_id = message.from_user.id
    text = message.text.strip()
    local_file = None
    new_file_path = None

    is_rename_reply = user_id in USER_RENAME_STATES

    if not is_rename_reply and user_id in USER_COOLDOWNS and time.time() < USER_COOLDOWNS[user_id]:
        remaining = int(USER_COOLDOWNS[user_id] - time.time())
        mins = remaining // 60
        secs = remaining % 60
        await message.reply_text(
            f"<blockquote><b>ᴄᴏᴏʟᴅᴏᴡɴ ᴘʀᴏɢʀᴇꜱꜱ ᴘʟᴇᴀꜱᴇ ᴡᴀɪᴛ {fancy_num(f'{mins} : {secs:02d}')} ꜱᴇᴄᴏɴᴅ ꜰᴏʀ ʜᴇᴀʟᴛʜ ᴛʜᴇɴ ꜱᴇɴᴅ ʏᴏᴜʀ ɴᴇxᴛ ʟɪɴᴋ</b></blockquote>"
        )
        return

    loop = asyncio.get_running_loop()

    if user_id in USER_RENAME_STATES:
        link_data = USER_RENAME_STATES.pop(user_id)
        original_url = link_data["url"]
        is_mf = link_data["is_mf"]
        is_dev = link_data["is_dev"]
        is_tb = link_data.get("is_tb", False)
        dlink = link_data.get("dlink")
        fsize = link_data.get("fsize", 0)
        oname = link_data.get("fname", "downloaded_document.bin")
        prompt_id = link_data.get("prompt_msg_id")
        user_msg_id = link_data.get("user_msg_id")
        chat_id = message.chat.id

        try:
            await client.delete_messages(chat_id=chat_id, message_ids=[prompt_id, message.id])
        except Exception:
            try:
                await client.delete_messages(chat_id=chat_id, message_ids=[prompt_id])
            except Exception:
                pass
            try:
                await client.delete_messages(chat_id=chat_id, message_ids=[message.id])
            except Exception:
                pass

        status_msg = await client.send_message(
            chat_id, "ᴘʀᴏꜱᴇꜱꜱɪɴɢ...⏳", parse_mode=ParseMode.HTML, reply_to_message_id=user_msg_id
        )
        await asyncio.sleep(4)

        try:
            if not dlink:
                if is_mf:
                    dlink, fsize, oname = await loop.run_in_executor(executor, extract_mediafire_link, original_url)
                elif is_dev:
                    dlink, fsize, oname = await loop.run_in_executor(executor, extract_devuploads_link, original_url)
                elif is_tb:
                    dlink, fsize, oname = await loop.run_in_executor(executor, extract_terabox_link, original_url)
                else:
                    dlink = original_url

            if not dlink:
                await status_msg.edit_text("The Download Failed ❌", parse_mode=ParseMode.HTML)
                return

            safe_oname = re.sub(r'[\\/*?:"<>|]+', "_", oname).strip() or "downloaded_file.bin"
            local_file = f"{user_id}_{int(time.time())}_{safe_oname}"
            new_name = re.sub(r'[\\/*?:"<>|]+', "_", text).strip()
            if "." not in new_name:
                ext = os.path.splitext(safe_oname)[1]
                new_name = new_name + ext

            detected_mime = [""]

            def dl_file():
                downloaded = 0
                start = time.time()
                last = [0]
                headers = {"User-Agent": "Mozilla/5.0"}
                if is_tb:
                    headers["Referer"] = "https://www.terabox.com/"
                    if TERABOX_COOKIE:
                        headers["Cookie"] = TERABOX_COOKIE.strip()

                with requests.get(dlink, headers=headers, stream=True, timeout=1200) as r:
                    r.raise_for_status()
                    detected_mime[0] = r.headers.get("content-type", "")
                    total = int(r.headers.get("content-length", 0)) or fsize or 0
                    with open(local_file, "wb") as f:
                        for chunk in r.iter_content(chunk_size=1 * 1024 * 1024):
                            if not chunk:
                                continue
                            f.write(chunk)
                            downloaded += len(chunk)
                            now = time.time()
                            is_complete = downloaded >= total and total > 0
                            if total > 0 and (now - last[0] > 10.0 or is_complete):
                                last[0] = now
                                percent = 100.0 if is_complete else ((downloaded / total) * 100)
                                speed = downloaded / (now - start + 0.001)
                                eta = 0 if is_complete else (total - downloaded) / speed if speed > 0 else 0
                                bar = get_progress_bar(percent)
                                txt = (
                                    f"<b><i>𝐌ᴇᴅɪᴀ ᴅᴏᴡɴʟᴏᴀᴅɪɴɢ :</i></b>\n\n"
                                    f"<code>{bar}</code>\n\n"
                                    f"<blockquote><b>ꜱɪᴢᴇ :</b> {fancy_num(human_readable_size(total))}\n"
                                    f"<b>ᴅᴏɴᴇ :</b> {fancy_num(human_readable_size(downloaded))}\n"
                                    f"<b>ꜱᴘᴇᴇᴅ :</b> {fancy_num(human_readable_size(speed))}\n"
                                    f"<b>ʟᴇꜰᴛ ᴇᴛᴀ :</b> {fancy_num(format_eta(eta))}</blockquote>\n\n"
                                    f"<blockquote><b>ᴛʜᴀɴᴋꜱ :</b> @URL_Uploadex_Robot</blockquote>"
                                )
                                try:
                                    fut = asyncio.run_coroutine_threadsafe(status_msg.edit_text(txt, parse_mode=ParseMode.HTML), loop)
                                    fut.result(timeout=3)
                                except Exception:
                                    pass

            await loop.run_in_executor(executor, dl_file)
            new_file_path = os.path.join(os.path.dirname(local_file) or ".", new_name)
            os.rename(local_file, new_file_path)
            local_file = None

            await status_msg.edit_text("<b><i>𝐏ʟᴇᴀꜱᴇ ᴡᴀɪᴛ ᴜᴘʟᴏᴀᴅɪɴɢ...</i></b>", parse_mode=ParseMode.HTML)
            await asyncio.sleep(4)
            upload_start = [time.time()]
            last_up = [0]

            async def upload_progress(current, total):
                now = time.time()
                is_complete = current >= total and total > 0
                percent = 100.0 if is_complete else ((current / total) * 100 if total > 0 else 0)
                if not is_complete and (now - last_up[0] < 14.0):
                    return
                last_up[0] = now
                speed = current / (now - upload_start[0] + 0.001)
                eta = 0 if is_complete else ((total - current) / speed if speed > 0 else 0)
                bar = get_progress_bar(percent)
                txt = (
                    f"<b><i>𝐌ᴇᴅɪᴀ ᴜᴘʟᴏᴀᴅɪɴɢ :</i></b>\n\n"
                    f"<code>{bar}</code>\n\n"
                    f"<blockquote><b>ꜱɪᴢᴇ :</b> {fancy_num(human_readable_size(total))}\n"
                    f"<b>ᴅᴏɴᴇ :</b> {fancy_num(human_readable_size(current))}\n"
                    f"<b>ꜱᴘᴇᴇᴅ :</b> {fancy_num(human_readable_size(speed))}\n"
                    f"<b>ʟᴇꜰᴛ ᴇᴛᴀ :</b> {fancy_num(format_eta(eta))}</blockquote>\n\n"
                    f"<blockquote><b>ᴛʜᴀɴᴋꜱ :</b> @URL_Uploadex_Robot</blockquote>"
                )
                try:
                    await status_msg.edit_text(txt, parse_mode=ParseMode.HTML)
                except Exception:
                    pass

            # Checking system: Terabox link video hai toh video, warna file/document
            if is_tb and is_video_file(new_name, detected_mime[0]):
                await client.send_video(
                    chat_id=message.chat.id,
                    video=new_file_path,
                    file_name=new_name,
                    progress=upload_progress,
                    reply_to_message_id=user_msg_id,
                )
            else:
                await client.send_document(
                    chat_id=message.chat.id,
                    document=new_file_path,
                    file_name=new_name,
                    progress=upload_progress,
                    force_document=True,
                    reply_to_message_id=user_msg_id,
                )

            try:
                await status_msg.delete()
            except Exception:
                pass
            USER_COOLDOWNS[user_id] = time.time() + 120
            await start_cooldown_countdown(client, chat_id, user_id, reply_to_message_id=user_msg_id)
        except Exception as e:
            try:
                await status_msg.edit_text(f"❌ Error: <code>{str(e)[:300]}</code>", parse_mode=ParseMode.HTML)
            except Exception:
                pass
        finally:
            safe_remove(local_file)
            safe_remove(new_file_path)
            gc.collect()
        return

    add_user(user_id)
    await react_user_message(message)
    if not await check_join(client, user_id):
        await message.reply_text(
            "<b>ᴅᴇᴀʀ, ꜰɪʀꜱᴛ ᴊᴏɪɴ ᴍʏ ᴄʜᴀɴɴᴇʟ ᴛʜᴇɴ ᴄʟɪᴄᴋ ᴠᴇʀɪꜰʏ ʙᴜᴛᴛᴏɴ ᴛᴏ ᴄᴏɴᴛɪɴᴜᴇ 🤨</b>",
            reply_markup=get_join_keyboard(),
            parse_mode=ParseMode.HTML,
        )
        return

    is_mf = "mediafire.com" in text
    is_dev = "devuploads.com" in text
    is_tb = is_terabox_url(text)

    if is_mf or is_dev or is_tb:
        proc_msg = await message.reply_text("ᴘʀᴏꜱᴇꜱꜱɪɴɢ...⏳", parse_mode=ParseMode.HTML, reply_to_message_id=message.id)
        await asyncio.sleep(10)
        if is_mf:
            dlink, fsize, fname = await loop.run_in_executor(executor, extract_mediafire_link, text)
        elif is_dev:
            dlink, fsize, fname = await loop.run_in_executor(executor, extract_devuploads_link, text)
        else:
            dlink, fsize, fname = await loop.run_in_executor(executor, extract_terabox_link, text)

        if not dlink:
            await proc_msg.edit_text("<b>This Link Expired or Unsupported ❌</b>", parse_mode=ParseMode.HTML)
            return

        kind_label = "Video 🎬" if (is_tb and is_video_file(fname or "")) else "File 📄"
        USER_RENAME_STATES[user_id] = {
            "url": text,
            "dlink": dlink,
            "fsize": fsize or 0,
            "fname": fname or "file.bin",
            "is_mf": is_mf,
            "is_dev": is_dev,
            "is_tb": is_tb,
            "prompt_msg_id": proc_msg.id,
            "user_msg_id": message.id,
        }
        txt = (
            f"<blockquote><b>𝐅ɪʟᴇ 𝐍ᴀᴍᴇ :</b> <code>{fname}</code>\n"
            f"<b>ꜱɪᴢᴇ :</b> <code>{fancy_num(human_readable_size(fsize or 0))}</code>\n"
            f"<b>ᴛʏᴘᴇ :</b> <code>{kind_label}</code></blockquote>\n"
            f"<blockquote><b>𝐍ᴏᴡ ꜱᴇɴᴅ ᴍᴇ ɴᴇᴡ ɴᴀᴍᴇ ✎</b></blockquote>\n"
        )
        await proc_msg.edit_text(txt, parse_mode=ParseMode.HTML)
        return

    elif text.startswith("http://") or text.startswith("https://"):
        proc_msg = await message.reply_text("ᴘʀᴏꜱᴇꜱꜱɪɴɢ...⏳", parse_mode=ParseMode.HTML, reply_to_message_id=message.id)
        await asyncio.sleep(10)
        try:
            head_r = requests.head(text, headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=True, timeout=20)
            fsize = int(head_r.headers.get("content-length", 0))
            fname = text.split("/")[-1].split("?")[0] or "file.bin"
            USER_RENAME_STATES[user_id] = {
                "url": text,
                "dlink": text,
                "fsize": fsize,
                "fname": fname,
                "is_mf": False,
                "is_dev": False,
                "is_tb": False,
                "prompt_msg_id": proc_msg.id,
                "user_msg_id": message.id,
            }
            txt = (
                f"<blockquote><b>𝐅ɪʟᴇ 𝐍ᴀᴍᴇ :</b> <code>{fname}</code>\n"
                f"<b>ꜱɪᴢᴇ :</b> <code>{fancy_num(human_readable_size(fsize))}</code></blockquote>\n"
                f"<blockquote><b>𝐍ᴏᴡ ꜱᴇɴᴅ ᴍᴇ ɴᴇᴡ ɴᴀᴍᴇ ✎</b></blockquote>\n"
            )
            await proc_msg.edit_text(txt, parse_mode=ParseMode.HTML)
        except Exception:
            await proc_msg.edit_text("<b>Invalid Link ❌</b>", parse_mode=ParseMode.HTML)
        return


if __name__ == "__main__":
    print("URL Uploader Bot Starting")
    app.run()
