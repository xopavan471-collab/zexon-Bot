import os
import re
import time
import html
from urllib.parse import quote, urljoin
import aiohttp
from bs4 import BeautifulSoup
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = "8601586855:AAHu95CIkKk4FJ7IkKG_FSiDISWYjdDiJDI"
BYPASS_API_URL = "https://api.apiverve.com/v1/urlunshortener"
BYPASS_API_KEY = "apv_cfb9b533-5d3c-4af3-893e-63ea3d287f81"

URL_REGEX = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

SHORTENER_DOMAINS = (
    "aaa.srl",
    "alpharede.com",
    "bit.ly",
    "tinyurl.com",
    "shrink",
    "ouo.",
    "exe.io",
    "cutt.ly",
    "t.co",
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def is_valid_http_url(val) -> str | None:
    if not isinstance(val, str):
        return None
    val = val.strip()
    if val.startswith(("https://", "http://")) and " " not in val:
        return val
    return None


def is_mediafire_url(url: str) -> bool:
    low = url.lower()
    return "mediafire.com" in low and ("/file/" in low or "/download" in low or "?" in low)


def is_likely_shortener(url: str) -> bool:
    low = url.lower()
    return any(d in low for d in SHORTENER_DOMAINS)


def _extract_url_from_obj(obj) -> str | None:
    if isinstance(obj, str):
        return is_valid_http_url(obj)
    if isinstance(obj, dict):
        for key in (
            "unshortenedUrl",
            "unshortened_url",
            "bypassed_url",
            "destination",
            "longUrl",
            "long_url",
            "url",
            "result",
            "link",
            "bypass",
            "data",
        ):
            if key in obj:
                found = _extract_url_from_obj(obj[key])
                if found:
                    return found
    return None


async def bypass_via_api(session: aiohttp.ClientSession, url: str) -> str | None:
    """Aapke normal shortener bypass API se link nikalne ki koshish."""
    if not BYPASS_API_URL:
        return None

    try:
        req_headers = dict(HEADERS)
        params = None

        if "{url}" in BYPASS_API_URL:
            endpoint = BYPASS_API_URL.replace("{url}", quote(url, safe=""))
        elif BYPASS_API_URL.endswith(("=", "url=", "link=")):
            endpoint = BYPASS_API_URL + quote(url, safe="")
        else:
            endpoint = BYPASS_API_URL
            params = {"url": url}

        if BYPASS_API_KEY:
            req_headers["x-api-key"] = BYPASS_API_KEY
            if params is not None and "apiverve.com" not in endpoint:
                params["key"] = BYPASS_API_KEY

        async with session.get(
            endpoint,
            params=params,
            headers=req_headers,
            timeout=aiohttp.ClientTimeout(total=20),
        ) as resp:
            if resp.status != 200:
                return None

            content_type = resp.headers.get("Content-Type", "")
            if "application/json" in content_type:
                data = await resp.json(content_type=None)
                return _extract_url_from_obj(data)

            text = (await resp.text()).strip()
            return is_valid_http_url(text)
    except Exception:
        return None


async def custom_bypass_script(url: str) -> str | None:
    """Yahan apni custom bypass script ka logic lagayein."""
    return None


async def bypass_mediafire(session: aiohttp.ClientSession, url: str) -> str | None:
    """MediaFire page se direct download link nikaalne ki koshish."""
    try:
        async with session.get(
            url,
            headers=HEADERS,
            allow_redirects=True,
            timeout=aiohttp.ClientTimeout(total=25),
        ) as resp:
            final_url = str(resp.url)
            if (
                "mediafire.com" in final_url.lower()
                and "download" in final_url.lower()
                and "/file/" not in final_url.lower()
            ):
                return final_url
            html_text = await resp.text(errors="ignore")

        soup = BeautifulSoup(html_text, "html.parser")

        dl_btn = soup.find("a", id="downloadButton")
        if dl_btn:
            for attr in ("href", "data-scrambled-url"):
                val = dl_btn.get(attr)
                if val:
                    candidate = is_valid_http_url(urljoin(final_url, val.strip()))
                    if candidate and candidate != url:
                        return candidate

        patterns = [
            r"https?://download\d*\.mediafire\.com/[^\s\"'<>]+",
            r'data-scrambled-url\s*=\s*["\']([^"\']+)["\']',
        ]
        for pat in patterns:
            m = re.search(pat, html_text, re.I)
            if m:
                candidate = is_valid_http_url(urljoin(final_url, m.group(1).strip()))
                if candidate and candidate != url:
                    return candidate
    except Exception:
        return None

    return None


async def bypass_via_scraper(session: aiohttp.ClientSession, url: str) -> str | None:
    """Redirect chain, meta-refresh, ya simple HTML/JS target scraper."""
    try:
        async with session.get(
            url,
            headers=HEADERS,
            allow_redirects=True,
            timeout=aiohttp.ClientTimeout(total=20),
        ) as resp:
            final_url = str(resp.url)
            html_text = await resp.text(errors="ignore")

        soup = BeautifulSoup(html_text, "html.parser")
        meta = soup.find("meta", attrs={"http-equiv": re.compile("refresh", re.I)})
        if meta and meta.get("content"):
            m = re.search(r"url\s*=\s*['\"]?([^'\";]+)", meta["content"], re.I)
            if m:
                candidate = is_valid_http_url(urljoin(final_url, m.group(1).strip()))
                if candidate and candidate != url:
                    return candidate

        patterns = [
            r'window\.location(?:\.href)?\s*=\s*["\'](https?://[^"\']+)["\']',
            r'location\.replace\(\s*["\'](https?://[^"\']+)["\']\s*\)',
        ]
        for pat in patterns:
            m = re.search(pat, html_text, re.I)
            if m:
                candidate = is_valid_http_url(m.group(1).strip())
                if candidate and candidate != url:
                    return candidate

        valid_final = is_valid_http_url(final_url)
        if valid_final and valid_final != url:
            return valid_final
    except Exception:
        return None

    return None


async def resolve_link(url: str, max_hops: int = 6) -> tuple[str | None, str]:
    """MediaFire -> API -> Custom Script -> Scraper chain mein bypass."""
    current = url
    seen = {current}
    used_methods = []

    timeout = aiohttp.ClientTimeout(total=25)
    async with aiohttp.ClientSession(headers=HEADERS, timeout=timeout) as session:
        if is_mediafire_url(current):
            mf_direct = await bypass_mediafire(session, current)
            if mf_direct and mf_direct not in seen:
                return mf_direct, "MediaFire"

        for _ in range(max_hops):
            next_url = None
            method = None

            api_res = await bypass_via_api(session, current)
            if api_res and api_res not in seen:
                next_url, method = api_res, "API"

            if not next_url:
                script_res = await custom_bypass_script(current)
                if script_res and script_res not in seen:
                    next_url, method = script_res, "Custom Script"

            if not next_url:
                scrape_res = await bypass_via_scraper(session, current)
                if scrape_res and scrape_res not in seen:
                    next_url, method = scrape_res, "Scraper"

            if not next_url:
                break

            seen.add(next_url)
            used_methods.append(method)
            current = next_url

            if is_mediafire_url(current):
                mf_res = await bypass_mediafire(session, current)
                if mf_res and mf_res not in seen:
                    seen.add(mf_res)
                    used_methods.append("MediaFire")
                    current = mf_res
                    break

            if not is_likely_shortener(current):
                break

    if current != url:
        label = " -> ".join(dict.fromkeys(used_methods)) or "Resolver"
        return current, label
    return None, "Failed"


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    text = (
        "<i>Welcome Link Bypasser Bot ⚡ </i>\n\n"
        "I am normal link Bypass and I can solve links just send me link the we try to bypass it and givd you direct final link instantly."
        "IF you ready send me link to get started.\n───────────────────────"
    )
    await update.message.reply_text(
        text,
        parse_mode=ParseMode.HTML,
        reply_to_message_id=update.message.message_id,
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    match = URL_REGEX.search(update.message.text.strip())
    if not match:
        return

    raw_url = match.group(0).rstrip(").,]")
    start_time = time.monotonic()

    status_msg = await update.message.reply_text(
        "<i>Progress Bypassing...</i>",
        parse_mode=ParseMode.HTML,
        reply_to_message_id=update.message.message_id,
    )

    final_url, method = await resolve_link(raw_url)
    elapsed = int(time.monotonic() - start_time)

    safe_raw = html.escape(raw_url)
    safe_method = html.escape(method)

    if final_url:
        safe_final = html.escape(final_url)
        reply = (
            f"<blockquote><b>Original Link :</b></blockquote>\n"
            f"✅ {safe_raw}\n"
            f"<blockquote><b>Bypassed Link :</b></blockquote>\n"
            f"✅ {safe_final}\n\n"
            f"<blockquote><b>Elapsed : {elapsed} seconds</b></blockquote>\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"<blockquote><b>Powered @zexon_Bypass_Bot</b>\n"
            f"<i>Method: {safe_method}</i></blockquote>"
        )
    else:
        reply = (
            "<blockquote><b>Original Link :</b></blockquote>\n❌ Failed\n"
            f"<blockquote><b>Elapsed : {elapsed} seconds</b></blockquote>\n"
            f"<blockquote>ye link ko advance bypass ko do kyu ki me normal link ko hi bypass kar sakta hu.</blockquote>\n"
        )

    await status_msg.edit_text(
        reply,
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
    )


def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
