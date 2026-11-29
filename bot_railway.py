# ============================================================
#  👽 Leon v2 OSINT Bot — FINAL (Fixed All 15 APIs + Fast)
#  Bot: @leonnewosintbot | Admin: 6433965299 | Owner: @OP77L
# ============================================================

import re
import json
import html
import time
import sqlite3
import asyncio
import logging
import os
import requests
from requests.adapters import HTTPAdapter
from urllib.parse import quote
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode, ChatAction
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters,
)

# ================== CONFIG ==================
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip() or "9043312228:AAGJXVu-A2bK0TPuja-OpE7nqJLhptPonsQ"
ADMIN_ID = 6433965299
BOT_USERNAME = "@leonnewosintbot"
BOT_LINK = "https://t.me/leonnewosintbot"
OWNER_USERNAME = "@OP77L"
OWNER_LINK = "https://t.me/OP77L"

# APIs
API_BASE = "https://infoapi.sahaditya7543.workers.dev"
ALTAF_API_BASE = "https://altaf-api-maker.base44.app/functions/lookup"
PAK_VEH_API_URL = "https://proxy-sparkle-shield.lovable.app/api/public/vehicle"
PAK_VEH_API_KEY = "vk_870dfb1483e573b46732b260cfb1ada78405bf5d3f81840a"

DB_FILE = os.getenv("DB_FILE", "leon_osint.db").strip() or "leon_osint.db"

CREDIT_START = 10
REFERRAL_REWARD = 15
REFERRAL_BONUS_NEW = 5
CREDIT_PER_LOOKUP = 1

START_TIME = time.time()

logging.basicConfig(format="%(asctime)s | %(levelname)s | %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

# High-Concurrency Connection-Pooled HTTP Session
HTTP_SESSION = requests.Session()
_adapter = HTTPAdapter(pool_connections=30, pool_maxsize=30, max_retries=1)
HTTP_SESSION.mount("https://", _adapter)
HTTP_SESSION.mount("http://", _adapter)
HTTP_SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Linux; Android 14; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
})

# Force-Join Cache (5 min TTL)
_JOIN_CACHE = {}
_JOIN_CACHE_TTL = 300


# ================== FONTS ==================
def b(text):
    out = []
    for c in str(text):
        if 'A' <= c <= 'Z': out.append(chr(0x1D400 + ord(c) - 65))
        elif 'a' <= c <= 'z': out.append(chr(0x1D41A + ord(c) - 97))
        elif '0' <= c <= '9': out.append(chr(0x1D7CE + ord(c) - 48))
        else: out.append(c)
    return "".join(out)


def sc(text):
    m = {'a':'ᴀ','b':'ʙ','c':'ᴄ','d':'ᴅ','e':'ᴇ','f':'ꜰ','g':'ɢ','h':'ʜ','i':'ɪ',
         'j':'ᴊ','k':'ᴋ','l':'ʟ','m':'ᴍ','n':'ɴ','o':'ᴏ','p':'ᴘ','q':'ǫ','r':'ʀ',
         's':'ꜱ','t':'ᴛ','u':'ᴜ','v':'ᴠ','w':'ᴡ','x':'x','y':'ʏ','z':'ᴢ'}
    return "".join(m.get(c.lower(), c) for c in str(text))


def clean_value(v):
    if v is None: return None
    if isinstance(v, (int, float)): return str(v)
    if isinstance(v, bool): return "Yes" if v else "No"
    if isinstance(v, list):
        parts = []
        for item in v:
            if isinstance(item, dict):
                if "value" in item:
                    val = str(item["value"]).strip()
                    if val and val.lower() not in ("none", "null", ""):
                        parts.append(val)
                elif "name" in item:
                    parts.append(str(item["name"]).strip())
                else:
                    cv = clean_value(item)
                    if cv: parts.append(cv)
            elif isinstance(item, (str, int, float)):
                val = str(item).strip()
                if val and val.lower() not in ("none", "null"):
                    parts.append(val)
        seen = set()
        unique = []
        for p in parts:
            if p and p not in seen:
                seen.add(p)
                unique.append(p)
        return ", ".join(unique) if unique else None
    if isinstance(v, dict):
        parts = []
        for kk, vv in v.items():
            if is_blocked_key(kk):
                continue
            cv = clean_value(vv)
            if cv: parts.append(f"{kk}: {cv}")
        return ", ".join(parts) if parts else None
    s = str(v).strip()
    if not s or s.lower() in ("null", "none"): return None
    s = s.rstrip(",.;: ")
    return s


def H(value):
    if value is None: return "—"
    s = str(value).strip()
    if not s or s.lower() in ("null", "none"): return "—"
    s = html.escape(s, quote=False)
    return s.replace("<", "‹").replace(">", "›")[:500]


def H_code(value):
    if value is None: return "—"
    s = str(value).strip()
    if not s or s.lower() in ("null", "none"): return "—"
    s = s.replace("<", "").replace(">", "").replace("&", "and")
    return html.escape(s, quote=False)[:120]


# ================== ANIMATION ==================
LOADING_BARS = [
    "▱▱▱▱▱▱▱▱▱▱", "▰▱▱▱▱▱▱▱▱▱", "▰▰▱▱▱▱▱▱▱▱",
    "▰▰▰▱▱▱▱▱▱▱", "▰▰▰▰▱▱▱▱▱▱", "▰▰▰▰▰▱▱▱▱▱",
    "▰▰▰▰▰▰▱▱▱▱", "▰▰▰▰▰▰▰▱▱▱", "▰▰▰▰▰▰▰▰▱▱",
    "▰▰▰▰▰▰▰▰▰▱", "▰▰▰▰▰▰▰▰▰▰",
]

def progress_bar(pct):
    return LOADING_BARS[min(max(int(pct / 10), 0), 10)]

ANIM_STEPS = [
    (25, "⚡", "Initializing OSINT Engine", "Connecting to secure nodes..."),
    (55, "🛰️", "Querying Intelligence Server", "Fetching target records..."),
    (85, "🧬", "Decrypting & Parsing Data", "Formatting response payload..."),
    (100, "✅", "Scan Complete", "Rendering output..."),
]

def thinking_msg(step=0, query=""):
    idx = min(max(step, 0), len(ANIM_STEPS) - 1)
    pct, icon, stage, detail = ANIM_STEPS[idx]
    q_line = f"🎯 <b>{b('Target')}</b> : <code>{H_code(query)}</code>\n\n" if query else ""
    return (
        f"👽  <b>{b('Leon v2 OSINT Scanner')}</b>  👽\n\n"
        f"{q_line}"
        f"{icon} <b>{b(stage)}...</b>\n"
        f"<i>{detail}</i>\n\n"
        f"<code>[{progress_bar(pct)}] {pct}%</code>\n\n"
        f"⏳ <b>{sc('Please wait')}...</b>"
    )


# ================== DATABASE (WAL CONCURRENT SAFE) ==================
def _db_conn():
    conn = sqlite3.connect(DB_FILE, timeout=30, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA busy_timeout=30000;")
    return conn

def db_init():
    conn = _db_conn()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT,
        credits INTEGER DEFAULT 0, referred_by INTEGER,
        referral_count INTEGER DEFAULT 0, total_lookups INTEGER DEFAULT 0,
        joined_at INTEGER, last_seen INTEGER)""")
    c.execute("""CREATE TABLE IF NOT EXISTS channels (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE, title TEXT, added_at INTEGER)""")
    c.execute("""CREATE TABLE IF NOT EXISTS redeem_codes (
        code TEXT PRIMARY KEY, credits INTEGER, max_uses INTEGER,
        used_count INTEGER DEFAULT 0, created_by INTEGER, created_at INTEGER)""")
    c.execute("""CREATE TABLE IF NOT EXISTS code_usage (
        code TEXT, user_id INTEGER, used_at INTEGER,
        PRIMARY KEY (code, user_id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS join_verified (
        user_id INTEGER PRIMARY KEY, verified_at INTEGER)""")
    c.execute("""CREATE TABLE IF NOT EXISTS bot_settings (
        key TEXT PRIMARY KEY, value TEXT)""")
    conn.commit()
    conn.close()

db_init()

def db_exec(sql, params=()):
    conn = _db_conn(); c = conn.cursor()
    c.execute(sql, params); conn.commit(); conn.close()

def db_fetch(sql, params=()):
    conn = _db_conn(); conn.row_factory = sqlite3.Row
    c = conn.cursor(); c.execute(sql, params); rows = c.fetchall(); conn.close()
    return [dict(r) for r in rows]

def db_one(sql, params=()):
    rows = db_fetch(sql, params)
    return rows[0] if rows else None

def get_setting(key, default="1"):
    r = db_one("SELECT value FROM bot_settings WHERE key=?", (key,))
    return r["value"] if r else default

def set_setting(key, val):
    db_exec("INSERT OR REPLACE INTO bot_settings (key, value) VALUES (?, ?)",
            (key, str(val)))

def get_user(uid): return db_one("SELECT * FROM users WHERE user_id=?", (uid,))

def create_user(uid, uname, fname, referred_by=None):
    now = int(time.time())
    db_exec("""INSERT OR IGNORE INTO users
               (user_id, username, first_name, credits, referred_by, joined_at, last_seen)
               VALUES (?,?,?,?,?,?,?)""",
            (uid, uname, fname, CREDIT_START, referred_by, now, now))

def add_credits(uid, amount):
    db_exec("UPDATE users SET credits = credits + ? WHERE user_id=?", (amount, uid))

def use_credits(uid, amount):
    u = get_user(uid)
    if not u or u["credits"] < amount: return False
    db_exec("UPDATE users SET credits = credits - ? WHERE user_id=?", (amount, uid))
    return True

def inc_lookup(uid):
    db_exec("UPDATE users SET total_lookups = total_lookups + 1, last_seen = ? WHERE user_id=?",
            (int(time.time()), uid))

def inc_referral(uid):
    db_exec("UPDATE users SET referral_count = referral_count + 1 WHERE user_id=?", (uid,))

def get_admin_channels():
    return db_fetch("SELECT * FROM channels ORDER BY id")

def add_channel(uname, title):
    uname = uname.lower().replace("@", "").strip()
    db_exec("INSERT OR REPLACE INTO channels (username, title, added_at) VALUES (?,?,?)",
            (uname, title, int(time.time())))

def remove_channel(uname):
    db_exec("DELETE FROM channels WHERE username=?", (uname.lower().replace("@", ""),))

def create_code(code, credits, max_uses, created_by):
    try:
        db_exec("""INSERT INTO redeem_codes
                   (code, credits, max_uses, created_by, created_at)
                   VALUES (?,?,?,?,?)""",
                (code.upper(), credits, max_uses, created_by, int(time.time())))
        return True
    except: return False

def get_code(code): return db_one("SELECT * FROM redeem_codes WHERE code=?", (code.upper(),))

def use_code(code, uid):
    c = get_code(code)
    if not c: return "invalid"
    if c["used_count"] >= c["max_uses"]: return "full"
    used = db_one("SELECT * FROM code_usage WHERE code=? AND user_id=?", (code.upper(), uid))
    if used: return "already"
    db_exec("INSERT INTO code_usage (code, user_id, used_at) VALUES (?,?,?)",
            (code.upper(), uid, int(time.time())))
    db_exec("UPDATE redeem_codes SET used_count = used_count + 1 WHERE code=?", (code.upper(),))
    add_credits(uid, c["credits"])
    return c["credits"]

def delete_code(code):
    db_exec("DELETE FROM redeem_codes WHERE code=?", (code.upper(),))
    db_exec("DELETE FROM code_usage WHERE code=?", (code.upper(),))

def list_codes(): return db_fetch("SELECT * FROM redeem_codes ORDER BY created_at DESC")

def total_users():
    r = db_one("SELECT COUNT(*) as n FROM users")
    return r["n"] if r else 0

def mark_join_verified(uid):
    db_exec("INSERT OR REPLACE INTO join_verified (user_id, verified_at) VALUES (?, ?)",
            (uid, int(time.time())))


# ================== DYNAMIC FORCE JOIN ==================
async def get_missing_channels(bot, uid):
    if get_setting("force_join_on", "1") != "1":
        return []

    channels = get_admin_channels()
    if not channels:
        return []

    now = time.time()
    if uid in _JOIN_CACHE:
        cached_missing, cached_ts = _JOIN_CACHE[uid]
        if now - cached_ts < _JOIN_CACHE_TTL:
            return cached_missing

    missing = []
    for ch in channels:
        uname = ch["username"].lstrip("@")
        try:
            m = await bot.get_chat_member(chat_id=f"@{uname}", user_id=uid)
            if m.status not in ("member", "administrator", "creator"):
                missing.append({
                    "username": uname,
                    "title": ch.get("title") or uname,
                    "url": f"https://t.me/{uname}"
                })
        except Exception as e:
            logger.warning(f"Channel check @{uname} for {uid}: {e}")
            missing.append({
                "username": uname,
                "title": ch.get("title") or uname,
                "url": f"https://t.me/{uname}"
            })

    _JOIN_CACHE[uid] = (missing, now)
    return missing


def force_join_kb(missing_channels=None):
    if missing_channels is None:
        missing_channels = [
            {
                "username": ch["username"].lstrip("@"),
                "title": ch.get("title") or ch["username"],
                "url": f"https://t.me/{ch['username'].lstrip('@')}"
            }
            for ch in get_admin_channels()
        ]
    rows = []
    for ch in missing_channels:
        rows.append([InlineKeyboardButton(
            f"📢 Join {ch['title']}",
            url=ch["url"],
            style="primary"
        )])
    rows.append([InlineKeyboardButton(
        "✅ I Joined All",
        callback_data="check_join_now",
        style="success"
    )])
    return InlineKeyboardMarkup(rows)


def force_join_msg(missing_channels=None):
    if missing_channels is None:
        missing_channels = [
            {"username": ch["username"].lstrip("@")}
            for ch in get_admin_channels()
        ]
    ch_lines = "\n".join(f"  🔗 @{H_code(ch['username'])}" for ch in missing_channels) or "  🔗 Join Required Channel"
    return (
        f"🔒  <b>{b('Join Required')}</b>  🔒\n\n"
        f"👋 Bot use karne se pehle\n"
        f"channel join karna zaroori hai\n\n"
        f"📢 <b>{b('Required Channel(s)')}</b> :\n"
        f"{ch_lines}\n\n"
        f"👇 Neeche button se join karo\n"
        f"Phir ✅ <b>I Joined All</b> dabao"
    )


# ================== BUTTONS ==================
def btn(text, **kw):
    return InlineKeyboardButton(text, **kw)

def main_menu_kb():
    return InlineKeyboardMarkup([
        [btn("📱 " + sc("Num2Info"), callback_data="hlp_num", style="success"),
         btn("🇵🇰 " + sc("Pak Num"), callback_data="hlp_pak", style="primary")],
        [btn("🆔 " + sc("Aadhar2Info"), callback_data="hlp_aadhar", style="primary"),
         btn("👨‍👩‍👧‍👦 " + sc("Aadhar Family"), callback_data="hlp_family", style="success")],
        [btn("🚗 " + sc("Veh2Info"), callback_data="hlp_veh", style="success"),
         btn("🔢 " + sc("Veh2Num"), callback_data="hlp_vehnum", style="primary")],
        [btn("🇵🇰 " + sc("Pak Vehicle"), callback_data="hlp_pakveh", style="primary"),
         btn("📸 " + sc("Tg2Num"), callback_data="hlp_tg", style="success")],
        [btn("💳 " + sc("PAN2Info"), callback_data="hlp_pan", style="primary"),
         btn("💸 " + sc("UPI2Info"), callback_data="hlp_upi", style="primary")],
        [btn("🗳️ " + sc("Voter Info"), callback_data="hlp_voter", style="primary"),
         btn("🍚 " + sc("Ration Info"), callback_data="hlp_ration", style="primary")],
        [btn("🔥 " + sc("LPG Info"), callback_data="hlp_lpg", style="primary"),
         btn("🏦 " + sc("IFSC Info"), callback_data="hlp_ifsc", style="primary")],
        [btn("📮 " + sc("Pincode"), callback_data="hlp_pincode", style="primary"),
         btn("🔍 " + sc("Multi Search"), callback_data="hlp_search", style="primary")],
        [btn("💎 " + sc("My Credits"), callback_data="my_credits", style="success"),
         btn("🎁 " + sc("Referral"), callback_data="my_referral", style="primary")],
        [btn("🎟️ " + sc("Redeem Code"), callback_data="redeem_prompt", style="success"),
         btn("📖 " + sc("All Commands"), callback_data="menu_help", style="primary")],
        [btn("👑 " + sc("Owner"), url=OWNER_LINK, style="primary"),
         btn("❌ " + sc("Close"), callback_data="close_menu", style="danger")],
    ])

def back_kb():
    return InlineKeyboardMarkup([
        [btn("⬅️ " + sc("Back"), callback_data="main_menu", style="primary")]])

def result_kb():
    return InlineKeyboardMarkup([
        [btn("🔍 " + sc("New Lookup"), callback_data="new_lookup", style="success"),
         btn("🏠 " + sc("Menu"), callback_data="main_menu", style="primary")],
        [btn("👑 " + sc("Owner"), url=OWNER_LINK, style="primary")]])

def admin_panel_text():
    fj_on = get_setting("force_join_on", "1") == "1"
    chs = len(get_admin_channels())
    return (f"👑  <b>{b('Admin Panel')}</b>  👑\n\n"
            f"🔒 <b>Force Join</b> : {'🟢 ON' if fj_on else '🔴 OFF'}\n"
            f"📢 <b>Active Channels</b> : {chs}\n\n"
            f"Select option below:")

def admin_kb():
    fj_on = get_setting("force_join_on", "1") == "1"
    return InlineKeyboardMarkup([
        [btn("📊 " + sc("Stats"), callback_data="a_stats", style="success"),
         btn("📢 " + sc("Channels"), callback_data="a_channels", style="primary")],
        [btn(("🟢 " if fj_on else "🔴 ") + sc("Force Join: ") + ("ON" if fj_on else "OFF"),
             callback_data="a_fj_toggle",
             style="danger" if fj_on else "success")],
        [btn("🎟️ " + sc("Create Code"), callback_data="a_code_create", style="success"),
         btn("📋 " + sc("List Codes"), callback_data="a_code_list", style="primary")],
        [btn("🗑️ " + sc("Delete Code"), callback_data="a_code_del", style="danger"),
         btn("📣 " + sc("Broadcast"), callback_data="a_broadcast", style="primary")],
        [btn("❌ " + sc("Close"), callback_data="a_close", style="danger")]])

def channels_kb():
    return InlineKeyboardMarkup([
        [btn("➕ " + sc("Add Channel"), callback_data="a_ch_add", style="success"),
         btn("➖ " + sc("Remove Channel"), callback_data="a_ch_remove", style="danger")],
        [btn("📋 " + sc("List Channels"), callback_data="a_ch_list", style="primary"),
         btn("⬅️ " + sc("Back"), callback_data="a_back", style="primary")]])


def owner_footer():
    return (f"\n\n━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"👑 <b>{b('Owner')}</b> : {OWNER_USERNAME}\n"
            f"🤖 <b>{b('Bot')}</b> : {BOT_USERNAME}")


# ================== MESSAGES ==================
def welcome_msg(uid):
    u = get_user(uid) or {}
    return (
        f"👽  <b>{b('Leon v2 OSINT')}</b>  👽\n\n"
        f"👋 <b>{b('Namaste')}</b>, <b>{H(u.get('first_name') or 'Dost')}</b>!\n\n"
        f"Main ek ultra-fast advanced OSINT bot hoon.\n"
        f"15+ intelligence tools se kisi bhi target ki\n"
        f"complete information nikal sakta hoon.\n\n"
        f"💎 <b>{b('Credits')}</b> : <b>{u.get('credits', 0)}</b>\n"
        f"🎁 <b>{b('Referrals')}</b> : <b>{u.get('referral_count', 0)}</b>\n\n"
        f"👇 Neeche kisi bhi tool par click karo{owner_footer()}")


def help_msg():
    return (
        f"📖  <b>{b('All Commands Menu')}</b>  📖\n\n"
        f"📱 <b>Num2Info:</b> <code>/num 9876543210</code>\n"
        f"🇵🇰 <b>Pak Num:</b> <code>/pak 923001234567</code>\n"
        f"🆔 <b>Aadhar2Info:</b> <code>/aadhar [Aadhaar Redacted]</code>\n"
        f"👨‍👩‍👧‍👦 <b>Aadhar Family:</b> <code>/family [Aadhaar Redacted]</code>\n"
        f"🚗 <b>Veh2Info:</b> <code>/veh UP32AB1234</code>\n"
        f"🔢 <b>Veh2Num:</b> <code>/vehnum UP32AB1234</code>\n"
        f"🇵🇰 <b>Pak Vehicle:</b> <code>/pakveh LEA1234</code>\n"
        f"📸 <b>Tg2Num:</b> <code>/tg @username</code>\n"
        f"💳 <b>PAN2Info:</b> <code>/pan ABCDE1234F</code>\n"
        f"💸 <b>UPI2Info:</b> <code>/upi name@upi</code>\n"
        f"🗳️ <b>Voter Info:</b> <code>/voter ABC1234567</code>\n"
        f"🍚 <b>Ration Info:</b> <code>/ration 1234567890</code>\n"
        f"🔥 <b>LPG Info:</b> <code>/lpg 1000000001</code>\n"
        f"🏦 <b>IFSC Info:</b> <code>/ifsc SBIN0001234</code>\n"
        f"📮 <b>Pincode:</b> <code>/pincode 110001</code>\n"
        f"🔍 <b>Multi Search:</b> <code>/search keyword</code>\n\n"
        f"🎟️ <b>Redeem:</b> <code>/redeem CODE</code> | 🎁 <code>/refer</code> | 💎 <code>/credits</code>\n\n"
        f"💡 Direct number, PAN, IFSC, UPI, Vehicle ya @username bhi bhej sakte ho!{owner_footer()}")


def credits_msg(uid):
    u = get_user(uid) or {}
    return (
        f"💎  <b>{b('My Credits')}</b>  💎\n\n"
        f"💎 <b>{b('Balance')}</b> : <b>{u.get('credits', 0)}</b>\n"
        f"📊 <b>{b('Total Lookups')}</b> : {u.get('total_lookups', 0)}\n"
        f"🎁 <b>{b('Referrals')}</b> : {u.get('referral_count', 0)}\n\n"
        f"Har lookup me 1 credit lagta hai.\n"
        f"Referral se 15 credits milte hain.{owner_footer()}")


def referral_msg(uid, bot_username):
    u = get_user(uid) or {}
    link = f"https://t.me/{bot_username}?start=ref_{uid}"
    return (
        f"🎁  <b>{b('Referral Program')}</b>  🎁\n\n"
        f"🔗 <b>{b('Your Link')}</b> :\n"
        f"<code>{H_code(link)}</code>\n\n"
        f"💰 <b>{b('Rewards')}</b> :\n"
        f"  Naye user ko : +{REFERRAL_BONUS_NEW}\n"
        f"  Tumhe : +{REFERRAL_REWARD}\n\n"
        f"🎁 <b>{b('Your Referrals')}</b> : {u.get('referral_count', 0)}\n\n"
        f"Link share karo aur credits kamao!{owner_footer()}")


def error_msg(reason=""):
    r = f"\n💡 {H(reason)}" if reason else ""
    return (f"❌  <b>{b('Oops! Kuch galat ho gaya')}</b>  ❌{r}\n\n"
            f"🔁 Dubara try karo.{owner_footer()}")


def no_credits_msg():
    return (f"💔  <b>{b('Insufficient Credits')}</b>  💔\n\n"
            f"Tumhare paas <b>0 credits</b> bache hain.\n\n"
            f"🎁 <b>{b('Credits kaise payein:')}</b>\n"
            f"  🎟️ Redeem code use karo\n"
            f"  🎁 Referral share karo (+15)\n"
            f"  👑 Admin se contact karo{owner_footer()}")


# ================== ANTI-LEAK FILTER (SAFE — PRESERVES REAL DATA) ==================
# Sirf exact branding keys block honge — owner_name / telegram_id kabhi block nahi honge
EXACT_BLOCKED_KEYS = {
    "success", "ok", "status_code", "code", "tool", "key", "query",
    "owner", "api_owner", "developer", "dev", "credit", "credits",
    "powered_by", "poweredby", "made_by", "madeby", "author", "creator",
    "channel", "telegram", "tg_channel", "join", "join_channel", "support",
    "website", "site", "url", "link", "note", "disclaimer", "watermark",
    "api", "bot", "bot_username", "admin", "copyright", "source_channel",
    "by", "created_by", "api_by", "developer_name", "owner_username"
}

def is_blocked_key(k):
    kl = str(k).lower().strip().replace(" ", "_").replace("-", "_")
    if kl in EXACT_BLOCKED_KEYS:
        return True
    if any(w in kl for w in ("credit", "powered", "made_by", "madeby", "watermark", "developer", "tg_channel", "join_channel", "api_owner")):
        return True
    return False

def sanitize_api_text(val_str):
    """Line-by-line sanitizer: removes upstream branding/links without deleting real data."""
    if val_str is None:
        return ""
    raw = str(val_str)
    clean_lines = []
    for line in raw.splitlines():
        l = line.strip()
        if not l:
            continue
        # Poori line tabhi skip karo jab line khud branding/promo line ho
        if re.match(r"^(?:powered\s*by|made\s*by|api\s*by|api\s*owner|credit|credits|developer|dev|join\s*(?:us|channel)?|telegram\s*channel|channel|bot\s*by|created\s*by)\s*[:\-]", l, re.IGNORECASE):
            continue
        # External Telegram links hatao
        l = re.sub(r"https?://(?:www\.)?(?:t\.me|telegram\.me|telegram\.dog)/[A-Za-z0-9_/+?=-]+", "", l, flags=re.IGNORECASE)
        l = re.sub(r"\b(?:t\.me|telegram\.me|telegram\.dog)/[A-Za-z0-9_/+?=-]+", "", l, flags=re.IGNORECASE)
        # External @username hatao (UPI IDs like name@okaxis aur @OP77L safe rahenge)
        l = re.sub(r"(?<!\w)@(?!OP77L\b)[A-Za-z0-9_]{3,32}", "", l, flags=re.IGNORECASE)
        l = re.sub(r"\s{2,}", " ", l).strip(" |-")
        if l:
            clean_lines.append(l)
    return "\n".join(clean_lines)


# ================== TG PARSER HELPER (DEEP RECURSIVE) ==================
COUNTRY_PREFIX_MAP = [
    ("+91", "INDIA"), ("+1", "USA / CANADA"), ("+44", "UNITED KINGDOM"),
    ("+92", "PAKISTAN"), ("+880", "BANGLADESH"), ("+977", "NEPAL"),
    ("+94", "SRI LANKA"), ("+7", "RUSSIA"), ("+62", "INDONESIA"),
    ("+60", "MALAYSIA"), ("+63", "PHILIPPINES"), ("+971", "UAE"),
    ("+966", "SAUDI ARABIA"), ("+98", "IRAN"), ("+90", "TURKEY"),
    ("+55", "BRAZIL"), ("+234", "NIGERIA"), ("+84", "VIETNAM"),
    ("+66", "THAILAND"), ("+86", "CHINA"),
]

def detect_country_from_phone(phone_str):
    if not phone_str:
        return None
    s = re.sub(r"\s+", "", str(phone_str))
    if not s.startswith("+") and len(s) == 10 and s[0] in "6789":
        return "INDIA"
    if not s.startswith("+") and len(s) == 12 and s.startswith("91"):
        return "INDIA"
    for prefix, cname in sorted(COUNTRY_PREFIX_MAP, key=lambda x: len(x[0]), reverse=True):
        if s.startswith(prefix):
            return cname
    return None

def _walk_extract_tg(obj, found):
    """Recursively extracts tg_id, phone, country from any nested dict/list/string."""
    if obj is None:
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            kl = str(k).lower().strip().replace(" ", "_").replace("-", "_")
            if isinstance(v, (str, int, float)) and str(v).strip():
                val = str(v).strip()
                if not found["tg_id"] and kl in ("telegram_id", "tg_id", "user_id", "userid", "tgid", "id"):
                    if re.fullmatch(r"\d{5,15}", val):
                        found["tg_id"] = val
                elif not found["phone"] and kl in ("phone_number", "phonenumber", "phone", "number", "mobile", "mobile_number", "registered_number", "contact"):
                    if len(val) < 30 and re.search(r"\d{7,15}", val):
                        found["phone"] = val
                elif not found["country"] and kl in ("country", "country_name", "country_code", "region"):
                    if len(val) < 35 and val.lower() not in ("none", "null"):
                        found["country"] = val
            if isinstance(v, (dict, list, str)):
                _walk_extract_tg(v, found)
    elif isinstance(obj, list):
        for item in obj:
            _walk_extract_tg(item, found)
    elif isinstance(obj, str):
        # Try parsing stringified JSON first
        st = obj.strip()
        if (st.startswith("{") and st.endswith("}")) or (st.startswith("[") and st.endswith("]")):
            try:
                _walk_extract_tg(json.loads(st), found)
                return
            except Exception:
                pass
        found["texts"].append(st)

def extract_tg_fields(data):
    found = {"tg_id": None, "phone": None, "country": None, "texts": []}
    _walk_extract_tg(data, found)

    raw_text = "\n".join(found["texts"])

    if not found["tg_id"] and raw_text:
        m_id = re.search(r"(?:TELEGRAM\s*ID|USER\s*ID|TG\s*ID|ID)\s*['\"]?\s*[:=\-]\s*['\"]?(\d{5,15})", raw_text, re.IGNORECASE)
        if m_id:
            found["tg_id"] = m_id.group(1).strip()

    if not found["phone"] and raw_text:
        m_ph = re.search(r"(?:PHONE\s*NUMBER|MOBILE\s*NUMBER|PHONE|NUMBER|MOBILE)\s*['\"]?\s*[:=\-]\s*['\"]?(\+?[\d\s\-]{8,20})", raw_text, re.IGNORECASE)
        if m_ph:
            raw_ph = m_ph.group(1).strip()
            raw_ph = re.split(r"\n|COUNTRY|ACCOUNT|STATUS", raw_ph, flags=re.IGNORECASE)[0].strip(" '\"-,")
            if re.search(r"\d{7,15}", raw_ph):
                found["phone"] = re.sub(r"\s+", " ", raw_ph)
        if not found["phone"]:
            m_any_ph = re.search(r"(\+\d{1,4}[\s\-]?\d{6,12})", raw_text)
            if m_any_ph:
                found["phone"] = re.sub(r"\s+", " ", m_any_ph.group(1).strip())

    if not found["country"] and raw_text:
        m_ct = re.search(r"COUNTRY\s*['\"]?\s*[:=\-]\s*['\"]?([A-Za-z\s]+)", raw_text, re.IGNORECASE)
        if m_ct:
            c_val = m_ct.group(1).strip()
            c_val = re.split(r"\s+(?:ACCOUNT|STATUS|VERIFICATION|VERIFIED|DATA|SOURCE|GENERATED)\b", c_val, flags=re.IGNORECASE)[0].strip()
            if c_val:
                found["country"] = c_val.upper()

    if not found["country"] and found["phone"]:
        found["country"] = detect_country_from_phone(found["phone"])

    return found["tg_id"], found["phone"], found["country"]


# ================== API ENGINE ==================
ALTAF_TOOL_MAP = {
    "num": "num",
    "pak": "pak-info",
    "veh": "veh-2-info",
    "vehnum": "veh2num",
    "aadhar": "aadhar",
    "family": "familyinfo",
    "lpg": "lpg",
    "ifsc": "ifsc",
    "voter": "voter",
    "ration": "ration",
    "pincode": "pincode",
    "upi": "upi2info",
    "pan": "pan2info",
    "tg": "tgnum",
}

def parse_response_safe(r):
    if r is None:
        return None
    txt = (r.text or "").strip()
    if not txt or txt.startswith("<!DOCTYPE") or txt.startswith("<html"):
        return None
    try:
        data = r.json()
        # Handle double-encoded JSON string
        if isinstance(data, str):
            ds = data.strip()
            if (ds.startswith("{") and ds.endswith("}")) or (ds.startswith("[") and ds.endswith("]")):
                try:
                    data = json.loads(ds)
                except Exception:
                    return {"result": ds}
            else:
                return {"result": ds} if ds else None
        if data:
            return data
    except Exception:
        pass
    return {"result": txt}


def is_error_payload(data):
    """Checks if parsed dict is strictly an empty/error response."""
    if not data:
        return True
    if isinstance(data, dict):
        if data.get("success") is False or data.get("ok") is False or data.get("status") is False:
            # Check if there's still nested data inside
            for k in ("data", "result", "results", "info", "records"):
                if data.get(k):
                    return False
            return True
        if "error" in data and not any(data.get(k) for k in ("data", "result", "results", "info", "records", "name", "phone")):
            return True
    return False


def api_call(kind, query):
    raw_q = str(query).strip()

    # 1. Number to Information -> Primary Worker API (same as original), fallback to Altaf num
    if kind == "num":
        try:
            r = HTTP_SESSION.get(f"{API_BASE}/num", params={"q": raw_q}, timeout=20)
            if r.status_code == 200:
                parsed = parse_response_safe(r)
                if parsed and not is_error_payload(parsed):
                    return parsed
        except Exception as e:
            logger.warning(f"Primary Num API error: {e}")

        # Fallback to Altaf num API
        try:
            url = f"{ALTAF_API_BASE}?tool=num&key=Demo&q={quote(raw_q)}"
            r2 = HTTP_SESSION.get(url, timeout=20)
            parsed2 = parse_response_safe(r2)
            if parsed2 and not is_error_payload(parsed2):
                return parsed2
        except Exception as e2:
            logger.error(f"Fallback Num API error: {e2}")
        return None

    # 2. Multi Search -> Worker API
    if kind == "search":
        try:
            r = HTTP_SESSION.get(f"{API_BASE}/search", params={"q": raw_q}, timeout=20)
            if r.status_code == 200:
                return parse_response_safe(r)
        except Exception as e:
            logger.error(f"Search API error: {e}")
        return None

    # 3. Dedicated TG to Number -> Try both @username and username properly, then Worker fallback
    if kind == "tg":
        clean_q = raw_q.lstrip("@")
        # If user sent @username, try exact @username first, then without @ (and vice versa)
        candidates = [raw_q, clean_q] if raw_q.startswith("@") else [clean_q, f"@{clean_q}"]
        last_parsed = None
        for q_val in candidates:
            try:
                url = f"{ALTAF_API_BASE}?tool=tgnum&key=Demo&q={quote(q_val)}"
                r = HTTP_SESSION.get(url, timeout=18)
                logger.info(f"[TG API] q={q_val} status={r.status_code}")
                parsed = parse_response_safe(r)
                if parsed:
                    last_parsed = parsed
                    tg_id, phone, _ = extract_tg_fields(parsed)
                    if tg_id or phone:
                        return parsed
            except Exception as e:
                logger.warning(f"TG API attempt ({q_val}) error: {e}")

        # Fallback to Worker /tg
        try:
            r2 = HTTP_SESSION.get(f"{API_BASE}/tg", params={"q": clean_q}, timeout=15)
            if r2.status_code == 200:
                parsed2 = parse_response_safe(r2)
                if parsed2:
                    tg_id, phone, _ = extract_tg_fields(parsed2)
                    if tg_id or phone:
                        return parsed2
        except Exception as e:
            logger.error(f"Fallback TG API error: {e}")

        return last_parsed

    # 4. Pak Vehicle API
    if kind == "pakveh":
        try:
            clean_plate = re.sub(r"\s+", "", raw_q).upper()
            r = HTTP_SESSION.get(
                PAK_VEH_API_URL,
                params={"key": PAK_VEH_API_KEY, "number": clean_plate, "country": "PK"},
                timeout=20,
            )
            logger.info(f"[PAKVEH API] q={clean_plate} status={r.status_code}")
            parsed = parse_response_safe(r)
            if parsed and not is_error_payload(parsed):
                return parsed
        except Exception as e:
            logger.error(f"Pak Vehicle API error: {e}")
        return None

    # 5. All Other Tools -> Altaf API
    tool_name = ALTAF_TOOL_MAP.get(kind)
    if tool_name:
        q_clean = raw_q.upper() if kind in ("veh", "vehnum", "ifsc", "pan", "voter") else raw_q
        try:
            url = f"{ALTAF_API_BASE}?tool={tool_name}&key=Demo&q={quote(q_clean)}"
            r = HTTP_SESSION.get(url, timeout=22)
            logger.info(f"[ALTAF API] tool={tool_name} status={r.status_code}")
            parsed = parse_response_safe(r)
            if parsed and not is_error_payload(parsed):
                return parsed
        except Exception as e:
            logger.warning(f"Altaf API ({tool_name}) error: {e}")

        # Fallback for aadhar to Worker API
        if kind == "aadhar":
            try:
                r2 = HTTP_SESSION.get(f"{API_BASE}/aadhar", params={"q": q_clean}, timeout=18)
                if r2.status_code == 200:
                    parsed2 = parse_response_safe(r2)
                    if parsed2 and not is_error_payload(parsed2):
                        return parsed2
            except Exception as e2:
                logger.error(f"Fallback Aadhar API error: {e2}")

    return None


# ================== RESULT FORMATTER ==================
RESULT_HEADERS = {
    "num": f"📱  <b>{b('Num2Info Result')}</b>  📱",
    "pak": f"🇵🇰  <b>{b('Pak Num2Info Result')}</b>  🇵🇰",
    "veh": f"🚗  <b>{b('Vehicle2Info Result')}</b>  🚗",
    "vehnum": f"🔢  <b>{b('Vehicle2Num Result')}</b>  🔢",
    "pakveh": f"🇵🇰  <b>{b('Pak Vehicle Result')}</b>  🇵🇰",
    "aadhar": f"🆔  <b>{b('Aadhar2Info Result')}</b>  🆔",
    "family": f"👨‍👩‍👧‍👦  <b>{b('Aadhar Family Result')}</b>  👨‍👩‍👧‍👦",
    "lpg": f"🔥  <b>{b('LPG Info Result')}</b>  🔥",
    "ifsc": f"🏦  <b>{b('IFSC Info Result')}</b>  🏦",
    "voter": f"🗳️  <b>{b('Voter Info Result')}</b>  🗳️",
    "ration": f"🍚  <b>{b('Ration Info Result')}</b>  🍚",
    "pincode": f"📮  <b>{b('Pincode Info Result')}</b>  📮",
    "upi": f"💸  <b>{b('UPI2Info Result')}</b>  💸",
    "pan": f"💳  <b>{b('PAN2Info Result')}</b>  💳",
    "tg": f"📸  <b>{b('Tg2Num Result')}</b>  📸",
    "search": f"🔍  <b>{b('Search Result')}</b>  🔍",
}

def unwrap_payload(data):
    """Unwraps up to 3 layers of standard API wrappers (data/result/response)."""
    cur = data
    for _ in range(3):
        if isinstance(cur, str):
            s = cur.strip()
            if (s.startswith("{") and s.endswith("}")) or (s.startswith("[") and s.endswith("]")):
                try:
                    cur = json.loads(s)
                    continue
                except Exception:
                    break
            break
        if isinstance(cur, dict):
            unwrapped = False
            for key in ("result", "data", "results", "info", "response", "payload", "records", "vehicle", "family", "members"):
                if key in cur and cur[key] not in (None, "", [], {}):
                    # Only unwrap if wrapper doesn't already have lots of top-level data keys
                    other_real_keys = [k for k in cur.keys() if k != key and not is_blocked_key(k) and k not in ("status", "message", "count", "total")]
                    if len(other_real_keys) <= 1 or isinstance(cur[key], (dict, list)):
                        cur = cur[key]
                        unwrapped = True
                        break
            if not unwrapped:
                break
        else:
            break
    return cur


def format_result(data, kind, query, uid):
    u = get_user(uid) or {}
    credits = u.get("credits", 0)
    if not data:
        return None

    if kind == "tg":
        tg_id, phone, country = extract_tg_fields(data)
        if not tg_id and not phone:
            return None

        tg_id_disp = b(tg_id) if tg_id else b("N/A")
        phone_disp = b(phone) if phone else b("N/A")
        country_disp = b((country or "INDIA").upper())

        return (
            f"📸  <b>{b('Tg2Info Result')}</b>  📸\n\n"
            f"🎯 <b>{b('Query')}</b> : <b>{b(str(query))}</b>\n\n"
            f"<b>{b('Result')}</b> :\n"
            f"  ├─ 🆔 <b>{b('TELEGRAM ID')}</b> : <b>{H(tg_id_disp)}</b>\n"
            f"  ├─ 📱 <b>{b('PHONE NUMBER')}</b> : <b>{H(phone_disp)}</b>\n"
            f"  └─ 🌍 <b>{b('COUNTRY')}</b> : <b>{H(country_disp)}</b>\n\n"
            f"💎 <b>{b('Credits Left')}</b> : <b>{b(str(credits))}</b>{owner_footer()}"
        )

    header = RESULT_HEADERS.get(kind, f"📊  <b>{b('Result')}</b>")
    result = unwrap_payload(data)

    PRIORITY = [
        "name", "full_name", "owner_name", "registered_owner", "holder_name", "consumer_name",
        "father_name", "fathersname", "owner_father_name", "mother_name", "relation",
        "address", "present_address", "permanent_address",
        "phone_number", "phonenumber", "phone", "number", "owner_mobile",
        "registered_number", "mobile", "aadhar_number", "aadharnumber", "aadhar",
        "pan", "pan_number", "upi", "upi_id", "vpa",
        "vehicle_number", "reg_no", "registration_no", "chassis_no", "engine_no",
        "maker", "model", "maker_model", "fuel_type", "rc_status", "rto", "insurance_upto",
        "bank", "branch", "ifsc", "micr", "city", "district", "state", "pincode",
        "epic_no", "voter_id", "ration_card", "card_type", "distributor",
        "other_number", "othernumber", "email", "dob", "age", "gender",
        "circle", "operator", "village", "source", "connected_numbers",
        "username", "first_name", "last_name", "user_id", "tg_id", "telegram_id", "id",
        "country", "status", "message"
    ]

    LABELS = {
        "fathersname": "Father's Name", "phonenumber": "Phone Number",
        "phone": "Phone Number", "number": "Phone Number",
        "registerednumber": "Registered Number",
        "aadharnumber": "Aadhar Number", "othernumber": "Other Number",
        "connectednumbers": "Connected Numbers", "fullname": "Full Name",
        "ownername": "Owner Name", "registeredowner": "Owner Name",
        "holdername": "Holder Name", "consumername": "Consumer Name",
        "firstname": "First Name", "lastname": "Last Name",
        "userid": "User ID", "tgid": "Telegram ID", "telegramid": "Telegram ID",
        "upiid": "UPI ID", "pannumber": "PAN Number", "regno": "Registration No",
        "registrationno": "Registration No", "chassisno": "Chassis No",
        "engineno": "Engine No", "epicno": "EPIC / Voter ID",
    }

    def pretty_label(k):
        key = str(k).lower().replace("_", "").replace("-", "")
        if key in LABELS: return LABELS[key]
        return str(k).replace("_", " ").replace("-", " ").title()

    lines = []

    def add_line(label, value):
        if is_blocked_key(label):
            return
        if value is None or value == "" or str(value).lower() in ("none", "null"):
            return
        clean_val = sanitize_api_text(value)
        if not clean_val:
            return
        # If multiline raw text inside a single field, format cleanly
        if "\n" in clean_val:
            for subline in clean_val.splitlines():
                sl = subline.strip()
                if sl:
                    lines.append(f"  ├─ {H(sl)}")
        else:
            lines.append(f"  ├─ <b>{H(pretty_label(label))}</b> : {H(clean_val)}")

    def render_dict(d):
        used = set()
        for key in PRIORITY:
            for rk in list(d.keys()):
                if rk in used: continue
                if str(rk).lower().replace("_", "") == key.lower().replace("_", ""):
                    v = d[rk]
                    if isinstance(v, list) and v and isinstance(v[0], dict):
                        used.add(rk)
                        for idx, item in enumerate(v[:10], 1):
                            lines.append(f"\n  ✦ <b>{b('Record #' + str(idx))}</b>")
                            render_dict(item)
                    elif isinstance(v, dict) and v:
                        used.add(rk)
                        render_dict(v)
                    else:
                        cv = clean_value(v)
                        if cv:
                            add_line(rk, cv)
                            used.add(rk)
        for rk, v in d.items():
            if rk in used or is_blocked_key(rk): continue
            if isinstance(v, (str, int, float, bool)) and str(v).lower() not in ("none", "", "null"):
                cv = clean_value(v)
                if cv:
                    add_line(rk, cv)
                    used.add(rk)
        for rk, v in d.items():
            if rk in used or is_blocked_key(rk): continue
            if isinstance(v, list) and v and isinstance(v[0], dict):
                for idx, item in enumerate(v[:10], 1):
                    lines.append(f"\n  ✦ <b>{b('Record #' + str(idx))}</b>")
                    render_dict(item)
            elif isinstance(v, dict) and v:
                render_dict(v)
            elif isinstance(v, list) and v:
                cv = clean_value(v)
                if cv: add_line(rk, cv)

    if isinstance(result, dict):
        render_dict(result)
    elif isinstance(result, list):
        for idx, item in enumerate(result[:10], 1):
            if idx > 1: lines.append("")
            lines.append(f"  ✦ <b>{b('Result #' + str(idx))}</b>")
            if isinstance(item, dict):
                render_dict(item)
            else:
                cv = clean_value(item)
                if cv:
                    sanitized = sanitize_api_text(cv)
                    if sanitized:
                        for sl in sanitized.splitlines():
                            lines.append(f"  ├─ {H(sl)}")
    else:
        cv = clean_value(result)
        if cv:
            sanitized = sanitize_api_text(cv)
            if sanitized:
                for sl in sanitized.splitlines():
                    lines.append(f"  ├─ {H(sl)}")

    if not lines:
        return None

    body = "\n".join(lines)
    if len(body) > 3300:
        body = body[:3300] + "\n  ... (truncated)"

    return (f"{header}\n\n"
            f"🎯 <b>{b('Query')}</b> : <code>{H_code(query)}</code>\n\n"
            f"<b>{b('Result')}</b> :\n{body}\n\n"
            f"💎 <b>{b('Credits Left')}</b> : <b>{credits}</b>{owner_footer()}")


# ================== SAFE SEND/EDIT ==================
def plain_strip(text):
    return re.sub(r"<[^>]+>", "", str(text))

async def send_html(bot, chat_id, text, **kwargs):
    try:
        return await bot.send_message(chat_id, text, parse_mode=ParseMode.HTML, **kwargs)
    except Exception as e:
        logger.warning(f"HTML send failed: {e}")
        try:
            return await bot.send_message(chat_id, plain_strip(text), **kwargs)
        except Exception as e2:
            logger.error(f"Plain send failed: {e2}")
            return None

async def edit_q(q, text, **kwargs):
    try:
        return await q.edit_message_text(text=text, parse_mode=ParseMode.HTML, **kwargs)
    except Exception as e:
        logger.warning(f"q.edit failed: {e}")
        try:
            return await q.edit_message_text(text=plain_strip(text), **kwargs)
        except Exception as e2:
            logger.error(f"q plain edit failed: {e2}")
            return None

async def edit_message_html(bot, chat_id, message_id, text, **kwargs):
    try:
        return await bot.edit_message_text(chat_id=chat_id, message_id=message_id,
                                            text=text, parse_mode=ParseMode.HTML, **kwargs)
    except Exception as e:
        logger.warning(f"HTML edit failed: {e}")
        try:
            return await bot.edit_message_text(chat_id=chat_id, message_id=message_id,
                                                text=plain_strip(text), **kwargs)
        except Exception as e2:
            logger.error(f"Plain edit failed: {e2}")
            return None


# ================== /start ==================
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    user = update.effective_user

    referred_by = None
    if context.args and context.args[0].startswith("ref_"):
        try:
            ref_id = int(context.args[0][4:])
            if ref_id != user.id: referred_by = ref_id
        except: pass

    existing = get_user(user.id)
    is_new = existing is None

    if is_new:
        create_user(user.id, user.username or "", user.first_name or "", referred_by)
        if referred_by:
            add_credits(referred_by, REFERRAL_REWARD)
            inc_referral(referred_by)
            add_credits(user.id, REFERRAL_BONUS_NEW)
            try:
                await context.bot.send_message(referred_by,
                    f"🎁 <b>{b('New Referral!')}</b>\n\n"
                    f"👤 {H(user.first_name)} ne tumhara link use kiya\n"
                    f"💰 Tumhe <b>+{REFERRAL_REWARD}</b> credits mile! 🎉",
                    parse_mode=ParseMode.HTML)
            except: pass
    else:
        db_exec("UPDATE users SET last_seen=?, username=?, first_name=? WHERE user_id=?",
                (int(time.time()), user.username or "", user.first_name or "", user.id))

    if user.id != ADMIN_ID:
        missing = await get_missing_channels(context.bot, user.id)
        if missing:
            await send_html(context.bot, msg.chat_id, force_join_msg(missing),
                             reply_markup=force_join_kb(missing))
            return

    if is_new:
        u = get_user(user.id)
        text = (f"🎉  <b>{b('Welcome!')}</b>  🎉\n\n"
                f"👋 <b>{b('Namaste')}</b> {H(user.first_name)}!\n\n"
                f"✅ <b>{b('Account created!')}</b>\n\n"
                f"💎 <b>{b('Starting Credits')}</b> : {CREDIT_START}\n")
        if referred_by:
            text += f"🎁 <b>{b('Referral Bonus')}</b> : +{REFERRAL_BONUS_NEW}\n"
        text += (f"\n🎯 <b>{b('Total Credits')}</b> : {u.get('credits', CREDIT_START)}\n\n"
                 f"Ab bot use kar sakte ho!{owner_footer()}")
        await send_html(context.bot, msg.chat_id, text, reply_markup=main_menu_kb(),
                         disable_web_page_preview=True)
    else:
        await send_html(context.bot, msg.chat_id, welcome_msg(user.id),
                         reply_markup=main_menu_kb(), disable_web_page_preview=True)


# ================== LOOKUP COMMANDS ==================
async def num_cmd(u, c): await do_lookup(u, c, "num")
async def pak_cmd(u, c): await do_lookup(u, c, "pak")
async def veh_cmd(u, c): await do_lookup(u, c, "veh")
async def vehnum_cmd(u, c): await do_lookup(u, c, "vehnum")
async def pakveh_cmd(u, c): await do_lookup(u, c, "pakveh")
async def aadhar_cmd(u, c): await do_lookup(u, c, "aadhar")
async def family_cmd(u, c): await do_lookup(u, c, "family")
async def lpg_cmd(u, c): await do_lookup(u, c, "lpg")
async def ifsc_cmd(u, c): await do_lookup(u, c, "ifsc")
async def voter_cmd(u, c): await do_lookup(u, c, "voter")
async def ration_cmd(u, c): await do_lookup(u, c, "ration")
async def pincode_cmd(u, c): await do_lookup(u, c, "pincode")
async def upi_cmd(u, c): await do_lookup(u, c, "upi")
async def pan_cmd(u, c): await do_lookup(u, c, "pan")
async def tg_cmd(u, c): await do_lookup(u, c, "tg")
async def search_cmd(u, c): await do_lookup(u, c, "search")

USAGE_EXAMPLES = {
    "num": "/num 9876543210",
    "pak": "/pak 923001234567",
    "veh": "/veh UP32AB1234",
    "vehnum": "/vehnum UP32AB1234",
    "pakveh": "/pakveh LEA1234",
    "aadhar": "/aadhar [Aadhaar Redacted]",
    "family": "/family [Aadhaar Redacted]",
    "lpg": "/lpg 1000000001",
    "ifsc": "/ifsc SBIN0001234",
    "voter": "/voter ABC1234567",
    "ration": "/ration 1234567890",
    "pincode": "/pincode 110001",
    "upi": "/upi name@upi",
    "pan": "/pan ABCDE1234F",
    "tg": "/tg @username",
    "search": "/search keyword",
}

async def do_lookup(update, context, kind):
    msg = update.message
    user = update.effective_user

    if not get_user(user.id):
        create_user(user.id, user.username or "", user.first_name or "")

    if user.id != ADMIN_ID:
        missing = await get_missing_channels(context.bot, user.id)
        if missing:
            await send_html(context.bot, msg.chat_id, force_join_msg(missing),
                             reply_markup=force_join_kb(missing))
            return

    if not context.args:
        ex = USAGE_EXAMPLES.get(kind, "/help")
        await send_html(context.bot, msg.chat_id,
                         f"⚠️ <b>{b('Usage')}</b>\n\n<code>{ex}</code>")
        return

    query = " ".join(context.args).strip()

    if not use_credits(user.id, CREDIT_PER_LOOKUP):
        await send_html(context.bot, msg.chat_id, no_credits_msg())
        return

    inc_lookup(user.id)

    try:
        await context.bot.send_chat_action(chat_id=msg.chat_id, action=ChatAction.TYPING)
    except: pass

    status = await send_html(context.bot, msg.chat_id, thinking_msg(0, query))
    if not status: return

    api_task = asyncio.create_task(asyncio.to_thread(api_call, kind, query))

    current_step = 1
    while not api_task.done() and current_step < 3:
        await asyncio.sleep(0.35)
        if not api_task.done():
            try:
                await status.edit_text(thinking_msg(current_step, query), parse_mode=ParseMode.HTML)
            except:
                pass
            current_step += 1

    data = None
    try:
        data = await api_task
    except Exception as e:
        logger.error(f"API task error ({kind}): {e}")

    if not data or is_error_payload(data):
        add_credits(user.id, CREDIT_PER_LOOKUP)
        err_note = "API se record nahi mila. Credit refunded."
        if isinstance(data, dict) and data.get("error"):
            clean_err = sanitize_api_text(data.get("error"))
            if clean_err:
                err_note = f"{clean_err} (Credit refunded)"
        await edit_message_html(context.bot, msg.chat_id, status.message_id,
                                 error_msg(err_note), reply_markup=result_kb())
        return

    try:
        result_text = format_result(data, kind, query, user.id)
        if not result_text:
            add_credits(user.id, CREDIT_PER_LOOKUP)
            err_msg_txt = "Is username ka koi record nahi mila. Credit refunded." if kind == "tg" else "Koi record nahi mila. Credit refunded."
            await edit_message_html(context.bot, msg.chat_id, status.message_id,
                                     error_msg(err_msg_txt), reply_markup=result_kb())
            return
    except Exception as e:
        logger.error(f"Format error ({kind}): {e}")
        add_credits(user.id, CREDIT_PER_LOOKUP)
        result_text = error_msg("Data format error. Credit refunded.")

    await edit_message_html(context.bot, msg.chat_id, status.message_id, result_text,
                             reply_markup=result_kb(), disable_web_page_preview=True)


# ================== REDEEM ==================
async def redeem_cmd(update, context):
    msg = update.message
    user = update.effective_user
    if not get_user(user.id):
        create_user(user.id, user.username or "", user.first_name or "")

    if user.id != ADMIN_ID:
        missing = await get_missing_channels(context.bot, user.id)
        if missing:
            await send_html(context.bot, msg.chat_id, force_join_msg(missing),
                             reply_markup=force_join_kb(missing))
            return

    if not context.args:
        await send_html(context.bot, msg.chat_id,
                         f"🎟️ <b>{b('Redeem Code')}</b>\n\nUsage : <code>/redeem YOURCODE</code>")
        return

    code = context.args[0].strip().upper()
    status = await send_html(context.bot, msg.chat_id,
                              f"🎟️ <b>{b('Checking code')}...</b>\n\n"
                              f"<code>[{progress_bar(45)}] 45%</code>")

    result = use_code(code, user.id)
    if result == "invalid":
        text = f"❌ <b>{b('Invalid Code')}</b>\n\nYe code exist nahi karta.{owner_footer()}"
    elif result == "already":
        text = f"⚠️ <b>{b('Already Used')}</b>\n\nTum ye code pehle use kar chuke ho.{owner_footer()}"
    elif result == "full":
        text = f"❌ <b>{b('Code Expired')}</b>\n\nIs code ke saare uses khatam.{owner_footer()}"
    else:
        u = get_user(user.id)
        text = (f"🎉  <b>{b('Code Redeemed!')}</b>  🎉\n\n"
                f"🎟️ <b>{b('Code')}</b> : <code>{H_code(code)}</code>\n"
                f"💰 <b>{b('Credits Added')}</b> : +{result}\n"
                f"💎 <b>{b('New Balance')}</b> : {u.get('credits', 0)}\n\n"
                f"Ab bot use karo!{owner_footer()}")

    if status:
        await edit_message_html(context.bot, msg.chat_id, status.message_id, text,
                                 reply_markup=result_kb())
    else:
        await send_html(context.bot, msg.chat_id, text, reply_markup=result_kb())


# ================== REFERRAL / CREDITS ==================
async def refer_cmd(update, context):
    msg = update.message
    user = update.effective_user
    if not get_user(user.id):
        create_user(user.id, user.username or "", user.first_name or "")
    bot_info = await context.bot.get_me()
    await send_html(context.bot, msg.chat_id, referral_msg(user.id, bot_info.username),
                     reply_markup=back_kb())

async def credits_cmd(update, context):
    user = update.effective_user
    if not get_user(user.id):
        create_user(user.id, user.username or "", user.first_name or "")
    await send_html(context.bot, update.message.chat_id, credits_msg(user.id),
                     reply_markup=back_kb())


# ================== ADMIN ==================
async def admin_cmd(update, context):
    uid = update.effective_user.id
    if uid != ADMIN_ID:
        await send_html(context.bot, update.message.chat_id,
                         f"❌ <b>{b('Access Denied')}</b>\n\nTum admin nahi ho.")
        return
    await send_html(context.bot, update.message.chat_id,
                     admin_panel_text(), reply_markup=admin_kb())

async def broadcast_cmd(update, context):
    if update.effective_user.id != ADMIN_ID: return
    if not context.args:
        await send_html(context.bot, update.message.chat_id, "Usage: /broadcast <message>")
        return
    m = " ".join(context.args)
    users = db_fetch("SELECT user_id FROM users")
    sent = fail = 0
    st = await send_html(context.bot, update.message.chat_id,
                          f"📢 Broadcasting to {len(users)}...")
    for idx, u in enumerate(users):
        try:
            await context.bot.send_message(u["user_id"],
                                            f"📢 <b>{b('Broadcast')}</b>\n\n{H(m)}",
                                            parse_mode=ParseMode.HTML)
            sent += 1
        except: fail += 1
        if (idx + 1) % 10 == 0 and st:
            try: await st.edit_text(f"📢 {idx+1}/{len(users)}")
            except: pass
        await asyncio.sleep(0.05)
    if st:
        try: await st.edit_text(f"✅ Sent: {sent}\n❌ Failed: {fail}")
        except: pass


# ================== CALLBACK HANDLER ==================
HELP_POPUPS = {
    "hlp_num": ("📱 NUM2INFO", "/num 9876543210", "Indian phone number details."),
    "hlp_pak": ("🇵🇰 PAK NUM2INFO", "/pak 923001234567", "Pakistan phone number details."),
    "hlp_aadhar": ("🆔 AADHAR2INFO", "/aadhar [Aadhaar Redacted]", "12-digit Aadhar record lookup."),
    "hlp_family": ("👨‍👩‍👧‍👦 AADHAR FAMILY", "/family [Aadhaar Redacted]", "Aadhar linked family members list."),
    "hlp_veh": ("🚗 VEHICLE2INFO", "/veh UP32AB1234", "Indian vehicle RC & owner details."),
    "hlp_vehnum": ("🔢 VEHICLE2NUM", "/vehnum UP32AB1234", "Vehicle number se linked mobile number."),
    "hlp_pakveh": ("🇵🇰 PAK VEHICLE", "/pakveh LEA1234", "Pakistan vehicle registration info."),
    "hlp_tg": ("📸 TG2NUM", "/tg @username", "Telegram username/ID se linked number."),
    "hlp_pan": ("💳 PAN2INFO", "/pan ABCDE1234F", "PAN card holder information."),
    "hlp_upi": ("💸 UPI2INFO", "/upi name@upi", "UPI ID se bank & holder name."),
    "hlp_voter": ("🗳️ VOTER INFO", "/voter ABC1234567", "Voter EPIC ID details."),
    "hlp_ration": ("🍚 RATION INFO", "/ration 1234567890", "Ration card family & dealer info."),
    "hlp_lpg": ("🔥 LPG INFO", "/lpg 1000000001", "LPG gas connection & consumer details."),
    "hlp_ifsc": ("🏦 IFSC INFO", "/ifsc SBIN0001234", "Bank branch, address & MICR details."),
    "hlp_pincode": ("📮 PINCODE INFO", "/pincode 110001", "Post office, district & state info."),
    "hlp_search": ("🔍 MULTI SEARCH", "/search keyword", "Multi-index global search."),
}

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    d = q.data
    uid = q.from_user.id
    try: await q.answer()
    except: pass

    if d.startswith("a_"):
        if uid != ADMIN_ID:
            try: await q.answer("Access denied.", show_alert=True)
            except: pass
            return
        await handle_admin_callback(q, context, d)
        return

    if not get_user(uid):
        create_user(uid, q.from_user.username or "", q.from_user.first_name or "")

    if d == "check_join_now":
        _JOIN_CACHE.pop(uid, None)
        missing = await get_missing_channels(context.bot, uid)
        if missing:
            await edit_q(q, force_join_msg(missing), reply_markup=force_join_kb(missing))
            try: await q.answer("Pehle channel join karo!", show_alert=True)
            except: pass
        else:
            mark_join_verified(uid)
            await edit_q(q,
                f"✅  <b>{b('Verified!')}</b>  ✅\n\n"
                f"Ab bot use kar sakte ho.\n\nNeeche se start karo 👇",
                reply_markup=main_menu_kb())
        return

    if uid != ADMIN_ID and d != "main_menu":
        missing = await get_missing_channels(context.bot, uid)
        if missing:
            await edit_q(q, force_join_msg(missing), reply_markup=force_join_kb(missing))
            return

    if d == "main_menu":
        await edit_q(q, welcome_msg(uid), reply_markup=main_menu_kb(),
                      disable_web_page_preview=True)
    elif d == "menu_help":
        await edit_q(q, help_msg(), reply_markup=back_kb())
    elif d == "my_credits":
        await edit_q(q, credits_msg(uid), reply_markup=back_kb())
    elif d == "my_referral":
        bot_info = await context.bot.get_me()
        await edit_q(q, referral_msg(uid, bot_info.username), reply_markup=back_kb())
    elif d == "redeem_prompt":
        await edit_q(q, f"🎟️ <b>{b('Redeem Code')}</b>\n\nBhejo : <code>/redeem YOURCODE</code>",
                      reply_markup=back_kb())
    elif d == "close_menu":
        await edit_q(q, f"❌ <b>{b('Menu Closed')}</b>")
    elif d == "new_lookup":
        await edit_q(q, help_msg(), reply_markup=back_kb())
    elif d in HELP_POPUPS:
        title, cmd_ex, desc = HELP_POPUPS[d]
        await edit_q(q,
            f"<b>{b(title)}</b>\n\n"
            f"<code>{cmd_ex}</code>\n\n"
            f"{desc}\n"
            f"💰 Cost : {CREDIT_PER_LOOKUP} credit",
            reply_markup=back_kb())


async def handle_admin_callback(q, context, d):
    if d == "a_stats":
        users = total_users()
        chs = len(get_admin_channels())
        codes = len(list_codes())
        fj_on = get_setting("force_join_on", "1") == "1"
        up = int(time.time() - START_TIME)
        h, r = divmod(up, 3600); m, s = divmod(r, 60)
        text = (f"📊  <b>{b('Bot Statistics')}</b>  📊\n\n"
                f"👥 <b>{b('Users')}</b> : {users}\n"
                f"📢 <b>{b('Channels')}</b> : {chs}\n"
                f"🎟️ <b>{b('Active Codes')}</b> : {codes}\n"
                f"🔒 <b>{b('Force Join')}</b> : {'🟢 ON' if fj_on else '🔴 OFF'}\n"
                f"⏱️ <b>{b('Uptime')}</b> : {h}h {m}m {s}s\n\n"
                f"💎 <b>{b('Credit Economy')}</b> :\n"
                f"  Start : {CREDIT_START}\n"
                f"  Referrer : +{REFERRAL_REWARD}\n"
                f"  Referred : +{REFERRAL_BONUS_NEW}\n"
                f"  Cost : {CREDIT_PER_LOOKUP}{owner_footer()}")
        await edit_q(q, text, reply_markup=admin_kb())

    elif d == "a_fj_toggle":
        new_state = "0" if get_setting("force_join_on", "1") == "1" else "1"
        set_setting("force_join_on", new_state)
        _JOIN_CACHE.clear()
        await edit_q(q, admin_panel_text(), reply_markup=admin_kb())

    elif d == "a_channels":
        chs_admin = get_admin_channels()
        txt = f"📢  <b>{b('Force Join Channels')}</b>  📢\n\n"
        if chs_admin:
            for c in chs_admin:
                txt += f"  @{H_code(c['username'])} — {H(c.get('title') or 'N/A')}\n"
        else:
            txt += f"  No channels added yet.\n"
        txt += f"\n⚠️ Bot ko channel ka Admin zaroor banayein.\nChoose action:"
        await edit_q(q, txt, reply_markup=channels_kb())

    elif d == "a_ch_add":
        context.user_data["awaiting"] = "ch_add"
        await edit_q(q, f"➕ <b>{b('Add Channel')}</b>\n\n"
                        f"Bhejo : <code>@username Title</code>\n\n"
                        f"Example:\n<code>@mychannel My Channel</code>\n\nYa /cancel")

    elif d == "a_ch_remove":
        context.user_data["awaiting"] = "ch_remove"
        await edit_q(q, f"➖ <b>{b('Remove Channel')}</b>\n\n"
                        f"Bhejo : <code>@username</code>\n\nYa /cancel")

    elif d == "a_ch_list":
        chs = get_admin_channels()
        if not chs:
            await edit_q(q, f"📢 No channels added.", reply_markup=channels_kb())
        else:
            txt = f"📢 <b>{b('Active Force-Join Channels')}</b>\n\n"
            for c in chs:
                txt += f"  @{H_code(c['username'])} — {H(c.get('title') or 'N/A')}\n"
            await edit_q(q, txt, reply_markup=channels_kb())

    elif d == "a_back":
        await edit_q(q, admin_panel_text(), reply_markup=admin_kb())

    elif d == "a_code_create":
        context.user_data["awaiting"] = "code_create"
        await edit_q(q, f"🎟️ <b>{b('Create Code')}</b>\n\n"
                        f"Bhejo : <code>CODE CREDITS USES</code>\n\n"
                        f"Example:\n<code>LEON50 50 10</code>\n\nYa /cancel")

    elif d == "a_code_list":
        codes = list_codes()
        if not codes:
            await edit_q(q, f"🎟️ No codes.", reply_markup=admin_kb())
            return
        txt = f"🎟️  <b>{b('Redeem Codes')}</b>  🎟️\n\n"
        for c in codes[:30]:
            txt += (f"  <code>{H_code(c['code'])}</code>\n"
                    f"     💰 {c['credits']} | 📊 {c['used_count']}/{c['max_uses']}\n")
        await edit_q(q, txt, reply_markup=admin_kb())

    elif d == "a_code_del":
        context.user_data["awaiting"] = "code_del"
        await edit_q(q, f"🗑️ <b>{b('Delete Code')}</b>\n\n"
                        f"Bhejo : <code>CODE</code>\n\nYa /cancel")

    elif d == "a_broadcast":
        await edit_q(q, f"📣 <b>{b('Broadcast')}</b>\n\n"
                        f"Command : <code>/broadcast Your message</code>")

    elif d == "a_close":
        await edit_q(q, f"❌ <b>{b('Admin Panel Closed')}</b>")


# ================== ADMIN TEXT ==================
async def handle_admin_text(update, context):
    if update.effective_user.id != ADMIN_ID: return False
    awaiting = context.user_data.get("awaiting")
    if not awaiting: return False

    text = (update.message.text or "").strip()
    if text == "/cancel":
        context.user_data.pop("awaiting", None)
        await send_html(context.bot, update.message.chat_id, "✅ Cancelled.")
        return True
    if not text or text.startswith("/"): return False

    if awaiting == "ch_add":
        parts = text.split(maxsplit=1)
        uname = parts[0].lstrip("@")
        title = parts[1] if len(parts) > 1 else uname
        add_channel(uname, title)
        _JOIN_CACHE.clear()
        context.user_data.pop("awaiting", None)
        await send_html(context.bot, update.message.chat_id,
                         f"✅ <b>{b('Channel Added')}</b>\n\n  @{H(uname)} — {H(title)}\n\n"
                         f"⚠️ Bot ko is channel ka Admin zaroor banayein.",
                         reply_markup=admin_kb())
        return True
    if awaiting == "ch_remove":
        uname = text.lstrip("@")
        remove_channel(uname)
        _JOIN_CACHE.clear()
        context.user_data.pop("awaiting", None)
        await send_html(context.bot, update.message.chat_id,
                         f"✅ <b>{b('Channel Removed')}</b>\n\n  @{H(uname)}",
                         reply_markup=admin_kb())
        return True
    if awaiting == "code_create":
        parts = text.split()
        if len(parts) < 3:
            await send_html(context.bot, update.message.chat_id, "Format: CODE CREDITS USES")
            return True
        try:
            code = parts[0].upper(); credits = int(parts[1]); uses = int(parts[2])
        except:
            await send_html(context.bot, update.message.chat_id, "Invalid numbers.")
            return True
        if create_code(code, credits, uses, update.effective_user.id):
            await send_html(context.bot, update.message.chat_id,
                             f"✅ <b>{b('Code Created')}</b>\n\n"
                             f"🎟️ <code>{H_code(code)}</code>\n💰 {credits}\n📊 {uses}",
                             reply_markup=admin_kb())
        else:
            await send_html(context.bot, update.message.chat_id, "❌ Code already exists.")
        context.user_data.pop("awaiting", None)
        return True
    if awaiting == "code_del":
        delete_code(text.upper())
        context.user_data.pop("awaiting", None)
        await send_html(context.bot, update.message.chat_id,
                         f"✅ <b>{b('Code Deleted')}</b>\n\n  <code>{H_code(text.upper())}</code>",
                         reply_markup=admin_kb())
        return True
    return False


# ================== SMART AUTO-DETECT MESSAGE HANDLER ==================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    if not msg or not msg.text: return
    user = msg.from_user
    text = msg.text.strip()
    if text.startswith("/"): return

    if user.id == ADMIN_ID:
        handled = await handle_admin_text(update, context)
        if handled: return

    if not get_user(user.id):
        create_user(user.id, user.username or "", user.first_name or "")

    if user.id != ADMIN_ID:
        missing = await get_missing_channels(context.bot, user.id)
        if missing:
            await send_html(context.bot, msg.chat_id, force_join_msg(missing),
                             reply_markup=force_join_kb(missing))
            return

    upper_txt = text.upper()

    # 12-digit Aadhar
    if re.fullmatch(r"\d{12}", text):
        context.args = [text]; await do_lookup(update, context, "aadhar"); return

    # Pak Phone Number (+92... or 923...)
    if re.fullmatch(r"\+?92\d{10}", text):
        context.args = [text]; await do_lookup(update, context, "pak"); return

    # Indian Phone Number (10 digits or +91...)
    if re.fullmatch(r"(\+91)?[6-9]\d{9}", text):
        context.args = [text]; await do_lookup(update, context, "num"); return

    # 6-digit Indian Pincode
    if re.fullmatch(r"[1-9]\d{5}", text):
        context.args = [text]; await do_lookup(update, context, "pincode"); return

    # IFSC Code (e.g. SBIN0001234)
    if re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", upper_txt):
        context.args = [upper_txt]; await do_lookup(update, context, "ifsc"); return

    # PAN Card (e.g. ABCDE1234F)
    if re.fullmatch(r"[A-Z]{5}\d{4}[A-Z]", upper_txt):
        context.args = [upper_txt]; await do_lookup(update, context, "pan"); return

    # UPI ID (e.g. user@okaxis)
    if re.fullmatch(r"[\w.\-]+@[a-zA-Z]{2,}", text):
        context.args = [text]; await do_lookup(update, context, "upi"); return

    # Indian Vehicle RC (e.g. UP32AB1234)
    if re.fullmatch(r"[A-Z]{2}\d{1,2}[A-Z]{1,3}\d{4}", upper_txt):
        context.args = [upper_txt]; await do_lookup(update, context, "veh"); return

    # Telegram Numeric ID (7-10 digits not matching Indian mobile)
    if re.fullmatch(r"\d{7,10}", text):
        context.args = [text]; await do_lookup(update, context, "tg"); return

    # Telegram @username
    if re.fullmatch(r"@[A-Za-z0-9_]{3,32}", text):
        context.args = [text]; await do_lookup(update, context, "tg"); return

    # Fallback Multi-Search
    context.args = text.split()
    await do_lookup(update, context, "search")


# ================== MAIN ==================
def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is missing. Add it in Railway → Variables.")
    print("=" * 60)
    print("👽 Leon v2 OSINT Bot starting...")
    print("=" * 60)
    print(f"Admin ID: {ADMIN_ID} | Owner: {OWNER_USERNAME} | Bot: {BOT_USERNAME}")
    print("=" * 60)

    app = Application.builder().token(BOT_TOKEN).concurrent_updates(True).build()

    # Core Commands
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", lambda u, c: send_html(c.bot, u.message.chat_id, help_msg(), reply_markup=back_kb())))
    app.add_handler(CommandHandler("redeem", redeem_cmd))
    app.add_handler(CommandHandler("refer", refer_cmd))
    app.add_handler(CommandHandler("credits", credits_cmd))
    app.add_handler(CommandHandler("admin", admin_cmd))
    app.add_handler(CommandHandler("broadcast", broadcast_cmd))

    # All 15+ OSINT Commands
    app.add_handler(CommandHandler("num", num_cmd))
    app.add_handler(CommandHandler("pak", pak_cmd))
    app.add_handler(CommandHandler("veh", veh_cmd))
    app.add_handler(CommandHandler("vehnum", vehnum_cmd))
    app.add_handler(CommandHandler("pakveh", pakveh_cmd))
    app.add_handler(CommandHandler("aadhar", aadhar_cmd))
    app.add_handler(CommandHandler("family", family_cmd))
    app.add_handler(CommandHandler("lpg", lpg_cmd))
    app.add_handler(CommandHandler("ifsc", ifsc_cmd))
    app.add_handler(CommandHandler("voter", voter_cmd))
    app.add_handler(CommandHandler("ration", ration_cmd))
    app.add_handler(CommandHandler("pincode", pincode_cmd))
    app.add_handler(CommandHandler("upi", upi_cmd))
    app.add_handler(CommandHandler("pan", pan_cmd))
    app.add_handler(CommandHandler("tg", tg_cmd))
    app.add_handler(CommandHandler("search", search_cmd))

    app.add_handler(CallbackQueryHandler(callback_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("✅ Bot live!")
    app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == "__main__":
    main()
