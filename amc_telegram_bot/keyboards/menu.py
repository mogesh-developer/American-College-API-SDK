from telebot.types import ReplyKeyboardMarkup, KeyboardButton


def login_menu():

    markup = ReplyKeyboardMarkup(resize_keyboard=True, row_width=1)
    markup.add(KeyboardButton("🔐 Login"))
    return markup


def main_menu():

    markup = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)

    markup.add(
        KeyboardButton("🎓 Profile"), KeyboardButton("📊 Attendance"),
        KeyboardButton("🧮 Bunk Calculator"), KeyboardButton("📅 Timetable"),
        KeyboardButton("📝 Exam & Results"), KeyboardButton("🎟️ Hall Ticket"),
        KeyboardButton("🪪 ID Card"), KeyboardButton("📖 Syllabus"),
        KeyboardButton("💰 Fees"), KeyboardButton("💼 Placements"),
        KeyboardButton("📚 Electives"), KeyboardButton("🔔 Notifications"),
        KeyboardButton("📰 News"), KeyboardButton("🔄 Clear Cache"),
        KeyboardButton("⚙️ Settings"), KeyboardButton("🔓 Logout")
    )

    return markup



