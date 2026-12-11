from telebot import TeleBot
from telebot.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from ..database.sqlite import get_credentials
from ..utils.session_manager import session_manager
from amc_api.exceptions import AMCException


def placement_inline_menu():
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("📢 Job Vacancies", callback_data="place_vacancies"),
        InlineKeyboardButton("📝 My Applied Jobs", callback_data="place_applied")
    )
    return markup


def elective_inline_menu():
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("📚 Available Electives", callback_data="elec_available"),
        InlineKeyboardButton("✅ My Selections", callback_data="elec_my")
    )
    return markup


def register_handlers(bot: TeleBot):

    # Placements
    @bot.message_handler(func=lambda msg: msg.text == "💼 Placements")
    def handle_placements(message: Message):
        creds = get_credentials(message.chat.id)
        if not creds:
            bot.send_message(message.chat.id, "Please `/login` first to view placements.")
            return

        bot.send_message(
            message.chat.id,
            "💼 **Campus Placements & Job Vacancies**\n\nExplore opportunities and track your applications:",
            parse_mode="Markdown",
            reply_markup=placement_inline_menu()
        )

    # Electives
    @bot.message_handler(func=lambda msg: msg.text == "📚 Electives")
    def handle_electives(message: Message):
        creds = get_credentials(message.chat.id)
        if not creds:
            bot.send_message(message.chat.id, "Please `/login` first to view electives.")
            return

        bot.send_message(
            message.chat.id,
            "📚 **Elective Course Registrations**\n\nView available and selected elective subjects:",
            parse_mode="Markdown",
            reply_markup=elective_inline_menu()
        )

    # Digital ID Card
    @bot.message_handler(func=lambda msg: msg.text in ("🪪 ID Card", "/idcard"))
    def handle_id_card(message: Message):
        chat_id = message.chat.id
        creds = get_credentials(chat_id)
        if not creds:
            bot.send_message(chat_id, "Please `/login` first to view your Digital ID Card.")
            return

        loading_msg = bot.send_message(chat_id, "🔄 *Generating Digital Student ID Card...*", parse_mode="Markdown")
        try:
            client = session_manager.get_client(
                telegram_id=chat_id,
                reg_no=creds["reg_no"],
                dob=creds["dob"],
                token=creds.get("token")
            )
            p = client.profile()
            text = (
                "🪪 *THE AMERICAN COLLEGE — DIGITAL ID CARD*\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"👤 *Name:* `{p.student_name}`\n"
                f"🆔 *Register No:* `{p.register_no}`\n"
                f"🎓 *Course:* `{p.course_name}`\n"
                f"🏫 *Department:* `{p.department_name}`\n"
                f"📅 *Batch:* `{p.batch}` | *Year:* `{p.college_year}`\n"
                f"📚 *Semester:* `{p.semester}`\n"
                f"📞 *Mobile:* `{p.mobile}`\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            )
            bot.edit_message_text(text, chat_id=chat_id, message_id=loading_msg.message_id, parse_mode="Markdown")
        except Exception as e:
            bot.edit_message_text(f"❌ Failed to generate ID Card: {e}", chat_id=chat_id, message_id=loading_msg.message_id)

    # Syllabus
    @bot.message_handler(func=lambda msg: msg.text in ("📖 Syllabus", "/syllabus"))
    def handle_syllabus(message: Message):
        chat_id = message.chat.id
        creds = get_credentials(chat_id)
        if not creds:
            bot.send_message(chat_id, "Please `/login` first to view your syllabus.")
            return

        loading_msg = bot.send_message(chat_id, "🔄 *Fetching course syllabus from portal...*", parse_mode="Markdown")
        try:
            client = session_manager.get_client(
                telegram_id=chat_id,
                reg_no=creds["reg_no"],
                dob=creds["dob"],
                token=creds.get("token")
            )
            items = client.syllabus()
            if not items:
                text = "ℹ️ *No syllabus records found for your current semester.*"
            else:
                lines = [
                    "📖 *CURRENT SEMESTER SYLLABUS*",
                    "━━━━━━━━━━━━━━━━━━━━━━━━━",
                    "```",
                    f"{'Code':<11} {'Subject':<24}",
                    "-" * 36
                ]
                for it in items[:20]:
                    if isinstance(it, dict):
                        code = (it.get("subject_code") or it.get("sub_code") or "-")[:10]
                        name = (it.get("subject_name") or it.get("sub_name") or "Subject")[:23]
                        lines.append(f"{code:<11} {name:<24}")
                    else:
                        lines.append(str(it)[:35])
                lines.append("```")
                text = "\n".join(lines)
            bot.edit_message_text(text, chat_id=chat_id, message_id=loading_msg.message_id, parse_mode="Markdown")
        except Exception as e:
            bot.edit_message_text(f"❌ Failed to fetch syllabus: {e}", chat_id=chat_id, message_id=loading_msg.message_id)

    # Placement Callbacks
    @bot.callback_query_handler(func=lambda call: call.data.startswith("place_"))
    def handle_placement_callbacks(call: CallbackQuery):
        chat_id = call.message.chat.id
        creds = get_credentials(chat_id)
        if not creds:
            bot.answer_callback_query(call.id, "Please login first.")
            return

        client = session_manager.get_client(
            telegram_id=chat_id,
            reg_no=creds["reg_no"],
            dob=creds["dob"],
            token=creds.get("token")
        )

        bot.answer_callback_query(call.id, "Loading placement data...")

        if call.data == "place_vacancies":
            try:
                jobs = client.placement_vacancies()
                if not jobs:
                    text = "ℹ️ No active campus job openings right now."
                else:
                    lines = ["📢 **Campus Job Vacancies:**\n"]
                    for j in jobs[:8]:
                        pkg = f" | Package: `{j.salary_package}`" if j.salary_package else ""
                        lines.append(f"🏢 **{j.company_name}** - `{j.job_title}`{pkg}\n  Deadline: `{j.last_date or 'N/A'}`")
                    text = "\n".join(lines)
                bot.edit_message_text(text, chat_id=chat_id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=placement_inline_menu())
            except AMCException as e:
                bot.edit_message_text(f"❌ Failed to fetch vacancies: {e}", chat_id=chat_id, message_id=call.message.message_id, reply_markup=placement_inline_menu())

        elif call.data == "place_applied":
            try:
                applied = client.placement_applied()
                if not applied:
                    text = "ℹ️ You haven't applied for any jobs yet."
                else:
                    lines = ["📝 **Your Applied Jobs:**\n"]
                    for j in applied:
                        lines.append(f"• **{j.company_name}** ({j.job_title})")
                    text = "\n".join(lines)
                bot.edit_message_text(text, chat_id=chat_id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=placement_inline_menu())
            except AMCException as e:
                bot.edit_message_text(f"❌ Failed to fetch applied list: {e}", chat_id=chat_id, message_id=call.message.message_id, reply_markup=placement_inline_menu())

    # Electives Callbacks
    @bot.callback_query_handler(func=lambda call: call.data.startswith("elec_"))
    def handle_elective_callbacks(call: CallbackQuery):
        chat_id = call.message.chat.id
        creds = get_credentials(chat_id)
        if not creds:
            bot.answer_callback_query(call.id, "Please login first.")
            return

        client = session_manager.get_client(
            telegram_id=chat_id,
            reg_no=creds["reg_no"],
            dob=creds["dob"],
            token=creds.get("token")
        )

        bot.answer_callback_query(call.id, "Loading electives...")

        if call.data == "elec_available":
            try:
                subs = client.electives()
                if not subs:
                    text = "ℹ️ No elective courses open for registration."
                else:
                    lines = ["📚 **Available Electives:**\n"]
                    for s in subs[:10]:
                        lines.append(f"• `{s.subject_code}` - {s.subject_name}")
                    text = "\n".join(lines)
                bot.edit_message_text(text, chat_id=chat_id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=elective_inline_menu())
            except AMCException as e:
                bot.edit_message_text(f"❌ Failed to fetch electives: {e}", chat_id=chat_id, message_id=call.message.message_id, reply_markup=elective_inline_menu())

        elif call.data == "elec_my":
            try:
                selected = client.my_electives()
                if not selected:
                    text = "ℹ️ No electives currently selected."
                else:
                    lines = ["✅ **Your Selected Electives:**\n"]
                    for s in selected:
                        lines.append(f"• `{s.subject_code}` - {s.subject_name}")
                    text = "\n".join(lines)
                bot.edit_message_text(text, chat_id=chat_id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=elective_inline_menu())
            except AMCException as e:
                bot.edit_message_text(f"❌ Failed to fetch selection: {e}", chat_id=chat_id, message_id=call.message.message_id, reply_markup=elective_inline_menu())

