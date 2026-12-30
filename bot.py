import os
import sqlite3
import telebot

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 7220775941  # Telegram ID raqamingizni yozing

if not TOKEN:
    raise ValueError("BOT_TOKEN sozlanmagan!")

bot = telebot.TeleBot(TOKEN)

db = sqlite3.connect("movies.db", check_same_thread=False)
cur = db.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS movies (
    title TEXT PRIMARY KEY,
    file_id TEXT NOT NULL
)
""")
db.commit()

waiting_for_title = set()
waiting_for_video = {}

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(message, "🎌 Salom! Anime nomini yozing.")

@bot.message_handler(commands=["add"])
def add(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Bu buyruq faqat admin uchun.")
        return
    waiting_for_title.add(message.chat.id)
    bot.reply_to(message, "Anime nomini yuboring.")

@bot.message_handler(commands=["cancel"])
def cancel(message):
    waiting_for_title.discard(message.chat.id)
    waiting_for_video.pop(message.chat.id, None)
    bot.reply_to(message, "Bekor qilindi.")

@bot.message_handler(func=lambda m: m.chat.id in waiting_for_title and bool(m.text) and not m.text.startswith("/"))
def get_title(message):
    title = message.text.strip()
    waiting_for_title.discard(message.chat.id)
    waiting_for_video[message.chat.id] = title
    bot.reply_to(message, "Endi shu animeni videosini yuboring.")

@bot.message_handler(content_types=["video"])
def save_video(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Anime qo‘shish faqat admin uchun.")
        return

    title = waiting_for_video.get(message.chat.id)
    if not title:
        bot.reply_to(message, "Avval /add buyrug‘ini yuboring.")
        return

    cur.execute(
        "INSERT OR REPLACE INTO movies (title, file_id) VALUES (?, ?)",
        (title.lower(), message.video.file_id)
    )
    db.commit()
    waiting_for_video.pop(message.chat.id, None)
    bot.reply_to(message, "✅ Anime saqlandi!")

@bot.message_handler(func=lambda m: bool(m.text) and not m.text.startswith("/"))
def search_movie(message):
    cur.execute(
        "SELECT file_id FROM movies WHERE title = ?",
        (message.text.strip().lower(),)
    )
    row = cur.fetchone()

    if row:
        bot.send_video(message.chat.id, row[0], caption="🎬 Mana siz so‘ragan kino!")
    else:
        bot.reply_to(message, "❌ Anime topilmadi.")

bot.infinity_polling() import os
import sqlite3
import telebot

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 123456789  # Telegram ID raqamingizni yozing

if not TOKEN:
    raise ValueError("BOT_TOKEN sozlanmagan!")

bot = telebot.TeleBot(TOKEN)

db = sqlite3.connect("movies.db", check_same_thread=False)
cur = db.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS movies (
    title TEXT PRIMARY KEY,
    file_id TEXT NOT NULL
)
""")
db.commit()

waiting_for_title = set()
waiting_for_video = {}

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(message, "🎌 Salom! Anime nomini yozing.")

@bot.message_handler(commands=["add"])
def add(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Bu buyruq faqat admin uchun.")
        return
    waiting_for_title.add(message.chat.id)
    bot.reply_to(message, "Anime nomini yuboring.")

@bot.message_handler(commands=["cancel"])
def cancel(message):
    waiting_for_title.discard(message.chat.id)
    waiting_for_video.pop(message.chat.id, None)
    bot.reply_to(message, "Bekor qilindi.")

@bot.message_handler(func=lambda m: m.chat.id in waiting_for_title and bool(m.text) and not m.text.startswith("/"))
def get_title(message):
    title = message.text.strip()
    waiting_for_title.discard(message.chat.id)
    waiting_for_video[message.chat.id] = title
    bot.reply_to(message, "Endi shu Anime videosini yuboring.")

@bot.message_handler(content_types=["video"])
def save_video(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Anime qo‘shish faqat admin uchun.")
        return

    title = waiting_for_video.get(message.chat.id)
    if not title:
        bot.reply_to(message, "Avval /add buyrug‘ini yuboring.")
        return

    cur.execute(
        "INSERT OR REPLACE INTO movies (title, file_id) VALUES (?, ?)",
        (title.lower(), message.video.file_id)
    )
    db.commit()
    waiting_for_video.pop(message.chat.id, None)
    bot.reply_to(message, "✅ Anime saqlandi!")

@bot.message_handler(func=lambda m: bool(m.text) and not m.text.startswith("/"))
def search_movie(message):
    cur.execute(
        "SELECT file_id FROM movies WHERE title = ?",
        (message.text.strip().lower(),)
    )
    row = cur.fetchone()

    if row:
        bot.send_video(message.chat.id, row[0], caption="🎌 Mana siz soragan anime")
    else:
        bot.reply_to(message, "❌ Anime topilmadi.")

bot.infinity_polling()
