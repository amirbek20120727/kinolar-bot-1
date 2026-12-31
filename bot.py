
import os
import sqlite3
import telebot
from telebot import types

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID =  7220775941 # Haqiqiy Telegram ID raqamingiz
CHANNEL = "@k1noLand_kanal"
BOT_USERNAME = "K1noLand_bot"

if not TOKEN:
    raise ValueError("BOT_TOKEN topilmadi!")

bot = telebot.TeleBot(TOKEN)

db = sqlite3.connect("anime.db", check_same_thread=False)
cur = db.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS anime (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT UNIQUE,
    photo TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS episodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    anime_id INTEGER,
    number INTEGER,
    file_id TEXT,
    UNIQUE(anime_id, number)
)
""")
db.commit()

states = {}


@bot.message_handler(commands=["start"])
def start(message):
    args = message.text.split(maxsplit=1)

    if len(args) > 1 and args[1].startswith("anime_"):
        try:
            anime_id = int(args[1].replace("anime_", ""))
            show_episodes(message.chat.id, anime_id)
        except ValueError:
            bot.reply_to(message, "Havola noto‘g‘ri.")
        return

    bot.reply_to(message, "🎌 Salom! Anime nomini yozing.")


@bot.message_handler(commands=["add"])
def add(message):
    if message.from_user.id != ADMIN_ID:
        bot.reply_to(message, "Bu buyruq faqat admin uchun.")
        return

    states[message.from_user.id] = {"step": "title"}
    bot.reply_to(message, "Anime nomini yozing:")


@bot.message_handler(commands=["post"])
def post(message):
    if message.from_user.id != ADMIN_ID:
        return

    states[message.from_user.id] = {"step": "post_title"}
    bot.reply_to(message, "Kanalga joylanadigan anime nomini yozing:")


@bot.message_handler(commands=["cancel"])
def cancel(message):
    states.pop(message.from_user.id, None)
    bot.reply_to(message, "Bekor qilindi.")


@bot.message_handler(
    func=lambda m: m.from_user.id in states,
    content_types=["text"]
)
def process_text(message):
    uid = message.from_user.id
    state = states[uid]
    value = message.text.strip()

    if value.startswith("/"):
        return

    if state["step"] == "title":
        cur.execute(
            "INSERT OR IGNORE INTO anime(title) VALUES(?)",
            (value,)
        )
        db.commit()

        cur.execute("SELECT id FROM anime WHERE title=?", (value,))
        anime_id = cur.fetchone()[0]

        states[uid] = {
            "step": "number",
            "anime_id": anime_id
        }
        bot.reply_to(message, "Qism raqamini yozing (masalan 1):")

    elif state["step"] == "number":
        if not value.isdigit() or int(value) < 1:
            bot.reply_to(message, "To‘g‘ri qism raqamini yozing.")
            return

        state["number"] = int(value)
        state["step"] = "video"
        bot.reply_to(message, "Endi video yuboring:")

    elif state["step"] == "post_title":
        cur.execute("SELECT id FROM anime WHERE title=?", (value,))
        result = cur.fetchone()

        if not result:
            states.pop(uid, None)
            bot.reply_to(message, "Anime topilmadi. Avval /add bilan qo‘shing.")
            return

        state["anime_id"] = result[0]
        state["title"] = value
        state["step"] = "photo"
        bot.reply_to(message, "Endi anime rasmini yuboring:")


@bot.message_handler(content_types=["video"])
def save_video(message):
    if message.from_user.id != ADMIN_ID:
        return

    state = states.get(message.from_user.id)

    if not state or state.get("step") != "video":
        bot.reply_to(message, "Avval /add buyrug‘ini yuboring.")
        return

    cur.execute("""
        INSERT OR REPLACE INTO episodes(anime_id, number, file_id)
        VALUES (?, ?, ?)
    """, (
        state["anime_id"],
        state["number"],
        message.video.file_id
    ))
    db.commit()

    states.pop(message.from_user.id, None)
    bot.reply_to(message, "✅ Qism saqlandi! Yana qism qo‘shish uchun /add.")


@bot.message_handler(content_types=["photo"])
def save_photo(message):
    if message.from_user.id != ADMIN_ID:
        return

    state = states.get(message.from_user.id)

    if not state or state.get("step") != "photo":
        return

    anime_id = state["anime_id"]
    photo_id = message.photo[-1].file_id
    title = state["title"]

    cur.execute(
        "UPDATE anime SET photo=? WHERE id=?",
        (photo_id, anime_id)
    )
    db.commit()

    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton(
        "🎬 Tomosha qilish",
        url=f"https://t.me/{BOT_USERNAME}?start=anime_{anime_id}"
    ))

    try:
        bot.send_photo(
            CHANNEL,
            photo_id,
            caption=f"🎌 {title}\n\nTomosha qilish uchun tugmani bosing!",
            reply_markup=keyboard
        )
        bot.reply_to(message, "✅ Anime kanalga joylandi!")
    except Exception as e:
        bot.reply_to(message, f"Kanalga joylashda xato: {e}")

    states.pop(message.from_user.id, None)


def show_episodes(chat_id, anime_id):
    cur.execute("SELECT title FROM anime WHERE id=?", (anime_id,))
    anime = cur.fetchone()

    if not anime:
        bot.send_message(chat_id, "Anime topilmadi.")
        return

    cur.execute("""
        SELECT number FROM episodes
        WHERE anime_id=?
        ORDER BY number
    """, (anime_id,))
    episodes = cur.fetchall()

    if not episodes:
        bot.send_message(chat_id, "Hozircha qismlar qo‘shilmagan.")
        return

    keyboard = types.InlineKeyboardMarkup(row_width=3)

    for (number,) in episodes:
        keyboard.add(types.InlineKeyboardButton(
            f"{number}-qism",
            callback_data=f"ep_{anime_id}_{number}"
        ))

    bot.send_message(
        chat_id,
        f"🎌 {anime[0]}\n\nQismni tanlang:",
        reply_markup=keyboard
    )


@bot.callback_query_handler(func=lambda c: c.data.startswith("ep_"))
def send_episode(call):
    try:
        _, anime_id, number = call.data.split("_")
        anime_id = int(anime_id)
        number = int(number)

        cur.execute("""
            SELECT file_id FROM episodes
            WHERE anime_id=? AND number=?
        """, (anime_id, number))

        result = cur.fetchone()

        if not result:
            bot.answer_callback_query(call.id, "Qism topilmadi.")
            return

        keyboard = types.InlineKeyboardMarkup(row_width=2)
        keyboard.add(
            types.InlineKeyboardButton(
                "📚 Barcha qismlar",
                callback_data=f"all_{anime_id}"
            ),
            types.InlineKeyboardButton(
                "🔢 Qism tanlash",
                callback_data=f"choose_{anime_id}"
            )
        )

        bot.answer_callback_query(call.id)
        bot.send_video(
            call.message.chat.id,
            result[0],
            caption=f"🎌 {number}-qism",
            reply_markup=keyboard
        )

    except Exception as e:
        bot.answer_callback_query(call.id, "Xatolik yuz berdi.")
        print(e)


@bot.callback_query_handler(func=lambda c: c.data.startswith("all_"))
def send_all_episodes(call):
    anime_id = int(call.data.split("_")[1])

    cur.execute("""
        SELECT number, file_id FROM episodes
        WHERE anime_id=?
        ORDER BY number
    """, (anime_id,))

    episodes = cur.fetchall()

    bot.answer_callback_query(call.id, "Barcha qismlar yuborilmoqda!")

    for number, file_id in episodes:
        bot.send_video(
            call.message.chat.id,
            file_id,
            caption=f"🎌 {number}-qism"
        )


@bot.callback_query_handler(func=lambda c: c.data.startswith("choose_"))
def choose_episode(call):
    anime_id = int(call.data.split("_")[1])
    bot.answer_callback_query(call.id)
    show_episodes(call.message.chat.id, anime_id)


@bot.message_handler(
    func=lambda m: bool(m.text) and not m.text.startswith("/")
)
def search_anime(message):
    cur.execute(
        "SELECT id FROM anime WHERE title=?",
        (message.text.strip(),)
    )
    result = cur.fetchone()

    if result:
        show_episodes(message.chat.id, result[0])
    else:
        bot.reply_to(message, "❌ Anime topilmadi.")


bot.infinity_polling()

       
