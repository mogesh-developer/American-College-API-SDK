from telebot import TeleBot
from telebot.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from ..utils.sdk_helper import get_client_for_user, UserNotRegistered
from ..utils.cache import user_cache


def settings_inline_menu(chat_id: int):
    notif_enabled = user_cache.get(chat_id, "notif_enabled")
    if notif_enabled is None:
        notif_enabled = True
    target_pct = user_cache.get(chat_id, "target_pct") or 75

    notif_lbl = "🔔 Alerts: ON" if notif_enabled else "🔕 Alerts: OFF"
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton(notif_lbl, callback_data="set_toggle_notif"),
        InlineKeyboardButton(f"🎯 Target: {target_pct}%", callback_data="set_cycle_target"),
        InlineKeyboardButton("🏫 Portal Info", callback_data="set_portal_info"),
        InlineKeyboardButton("🧹 Clear Cache", callback_data="set_clear_cache"),
        InlineKeyboardButton("💬🎤 Feedback", callback_data="set_voice_feedback"),
        InlineKeyboardButton("ℹ️ About", callback_data="set_about"),
        InlineKeyboardButton("🔄 Switch Account", callback_data="set_switch_account")
    )
    return markup


def feedback_inline_menu():
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("⭐⭐⭐⭐⭐ Super Useful!", callback_data="fb_5star"),
        InlineKeyboardButton("👍 Good & Fast", callback_data="fb_good"),
        InlineKeyboardButton("🐞 Report Issue", callback_data="fb_bug"),
        InlineKeyboardButton("💡 Suggest Feature", callback_data="fb_feature")
    )
    return markup


def register_handlers(bot: TeleBot):

    @bot.message_handler(func=lambda msg: msg.text in ("🔄 Clear Cache", "/clear_cache", "/clearcache"))
    def cmd_clear_cache(message: Message):
        chat_id = message.chat.id
        from ..utils.session_manager import session_manager, attendance_cache
        from ..database.sqlite import supabase

        session_manager.remove_client(chat_id)
        attendance_cache.pop(chat_id, None)
        user_cache.clear_user(chat_id)

        try:
            supabase.table("student_profiles").delete().eq("telegram_id", chat_id).execute()
            supabase.table("attendance").delete().eq("telegram_id", chat_id).execute()
        except Exception:
            pass

        bot.send_message(
            chat_id,
            "🧹 *Cache Cleared Successfully!*\n\nAll cached profile, attendance, and session tokens have been refreshed.",
            parse_mode="Markdown"
        )

    @bot.message_handler(func=lambda msg: msg.text in ("⚙️ Settings", "/settings"))
    def cmd_settings(message: Message):
        chat_id = message.chat.id
        try:
            client = get_client_for_user(chat_id)
        except UserNotRegistered:
            bot.send_message(chat_id, "Please tap **🔐 Login** first.", parse_mode="Markdown")
            return

        bot.send_message(
            chat_id,
            f"⚙️ *SETTINGS & PREFERENCES*\n━━━━━━━━━━━━━━━━━━━━━━━━━\n🆔 *Account:* `{client.reg_no}`\n\nChoose an option below:",
            parse_mode="Markdown",
            reply_markup=settings_inline_menu(chat_id)
        )

    @bot.callback_query_handler(func=lambda call: call.data.startswith("set_"))
    def handle_settings_callbacks(call: CallbackQuery):
        chat_id = call.message.chat.id
        msg_id = call.message.message_id

        if call.data == "set_toggle_notif":
            curr = user_cache.get(chat_id, "notif_enabled")
            curr = True if curr is None else curr
            user_cache.set(chat_id, "notif_enabled", not curr, ttl=86400 * 30)
            bot.answer_callback_query(call.id, f"Alerts {'enabled' if not curr else 'disabled'}!")
            bot.edit_message_reply_markup(chat_id=chat_id, message_id=msg_id, reply_markup=settings_inline_menu(chat_id))

        elif call.data == "set_cycle_target":
            curr = user_cache.get(chat_id, "target_pct") or 75
            nxt = {75: 80, 80: 85, 85: 75}.get(curr, 75)
            user_cache.set(chat_id, "target_pct", nxt, ttl=86400 * 30)
            bot.answer_callback_query(call.id, f"Attendance target set to {nxt}%")
            bot.edit_message_reply_markup(chat_id=chat_id, message_id=msg_id, reply_markup=settings_inline_menu(chat_id))

        elif call.data == "set_portal_info":
            bot.answer_callback_query(call.id, "Fetching portal info...")
            try:
                client = get_client_for_user(chat_id)
                s = client.settings()
                text = (
                    "🏫 *Portal Settings*\n━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"• *SMS Sender:* `{s.sms_sender_name}`\n"
                    f"• *Staff Biometric:* `{'Enabled' if s.biometric_teaching_enable == '1' else 'Disabled'}`\n"
                    f"• *Student Biometric:* `{'Enabled' if s.stud_biometric_enable == '1' else 'Disabled'}`"
                )
                bot.edit_message_text(text, chat_id=chat_id, message_id=msg_id, parse_mode="Markdown", reply_markup=settings_inline_menu(chat_id))
            except Exception as e:
                bot.edit_message_text(f"❌ Failed to fetch settings: {e}", chat_id=chat_id, message_id=msg_id, reply_markup=settings_inline_menu(chat_id))

        elif call.data == "set_clear_cache":
            bot.answer_callback_query(call.id, "Clearing cache...")
            cmd_clear_cache(call.message)

        elif call.data == "set_voice_feedback":
            bot.answer_callback_query(call.id)
            msg = bot.send_message(
                chat_id,
                "💬🎤 *Feedback & Review*\n\nTap a quick review below, **OR** send a **Voice Message** / type your own message:",
                parse_mode="Markdown",
                reply_markup=feedback_inline_menu()
            )
            bot.register_next_step_handler(msg, process_feedback_message)

        elif call.data == "set_about":
            bot.answer_callback_query(call.id)
            about_text = (
                "👨‍💻 *ABOUT THE DEVELOPER*\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🆔 *Roll No:* `25PCS205`\n"
                "🎓 *Class:* `II Year M.Sc. Computer Science`\n"
                "🏫 *College:* `The American College`\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "💡 _Crafted with care to make campus life smarter & faster._"
            )
            bot.edit_message_text(about_text, chat_id=chat_id, message_id=msg_id, parse_mode="Markdown", reply_markup=settings_inline_menu(chat_id))

        elif call.data == "set_switch_account":
            from ..database.sqlite import delete_credentials
            from ..utils.session_manager import session_manager
            from ..keyboards.menu import login_menu
            delete_credentials(chat_id)
            session_manager.remove_client(chat_id)
            user_cache.clear_user(chat_id)
            bot.answer_callback_query(call.id, "Logged out!")
            bot.send_message(chat_id, "🔄 Logged out. Tap **🔐 Login** below to sign in with another account.", parse_mode="Markdown", reply_markup=login_menu())

    @bot.callback_query_handler(func=lambda call: call.data.startswith("fb_"))
    def handle_quick_feedback(call: CallbackQuery):
        from ..database.sqlite import save_feedback
        from ..config import ADMIN_TELEGRAM_ID

        templates = {
            "fb_5star": "⭐⭐⭐⭐⭐ Super Useful!",
            "fb_good": "👍 Good & Fast",
            "fb_bug": "🐞 Report Issue",
            "fb_feature": "💡 Suggest Feature",
        }
        chosen = templates.get(call.data)
        if not chosen:
            return

        chat_id = call.message.chat.id
        username = call.from_user.username if call.from_user else None
        bot.clear_step_handler_by_chat_id(chat_id)
        bot.answer_callback_query(call.id, "Feedback recorded!")

        try:
            save_feedback(telegram_id=chat_id, username=username, feedback_type="text", text_message=chosen)
            if ADMIN_TELEGRAM_ID:
                try:
                    bot.send_message(int(ADMIN_TELEGRAM_ID), f"⭐ *Quick Feedback* from `{chat_id}` (@{username or 'N/A'}):\n\n{chosen}", parse_mode="Markdown")
                except Exception:
                    pass
            bot.edit_message_text(f"✅ *Thank you!* Recorded: `{chosen}`", chat_id=chat_id, message_id=call.message.message_id, parse_mode="Markdown")
        except Exception as e:
            bot.send_message(chat_id, f"❌ Could not save feedback: {e}")

    @bot.message_handler(commands=["about"])
    def cmd_about(message: Message):
        about_text = (
            "👨‍💻 *ABOUT THE DEVELOPER*\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "🆔 *Roll No:* `25PCS205`\n"
            "🎓 *Class:* `II Year M.Sc. Computer Science`\n"
            "🏫 *College:* `The American College`\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "💡 _Crafted with care to make campus life smarter & faster._"
        )
        bot.send_message(message.chat.id, about_text, parse_mode="Markdown")

    @bot.message_handler(commands=["feedback"])
    def cmd_feedback(message: Message):
        msg = bot.send_message(
            message.chat.id,
            "🎤 *Voice Feedback & Review*\n\nHold the microphone button and send a **Voice Message** (or type a message) to share your feedback!",
            parse_mode="Markdown"
        )
        bot.register_next_step_handler(msg, process_feedback_message)

    def process_feedback_message(message: Message):
        from ..database.sqlite import save_feedback
        from ..config import ADMIN_TELEGRAM_ID

        chat_id = message.chat.id
        username = message.from_user.username if message.from_user else None

        try:
            if message.voice:
                save_feedback(
                    telegram_id=chat_id,
                    username=username,
                    feedback_type="voice",
                    voice_file_id=message.voice.file_id,
                    duration=message.voice.duration
                )
                if ADMIN_TELEGRAM_ID:
                    try:
                        bot.send_message(int(ADMIN_TELEGRAM_ID), f"🎤 *New Voice Feedback* from `{chat_id}` (@{username or 'N/A'}):", parse_mode="Markdown")
                        bot.send_voice(int(ADMIN_TELEGRAM_ID), message.voice.file_id)
                    except Exception:
                        pass
                bot.send_message(chat_id, "✅ *Thank you!* Your voice feedback has been sent to the support team.", parse_mode="Markdown")
            elif message.text:
                save_feedback(
                    telegram_id=chat_id,
                    username=username,
                    feedback_type="text",
                    text_message=message.text
                )
                if ADMIN_TELEGRAM_ID:
                    try:
                        bot.send_message(int(ADMIN_TELEGRAM_ID), f"💬 *New Feedback* from `{chat_id}` (@{username or 'N/A'}):\n\n{message.text}", parse_mode="Markdown")
                    except Exception:
                        pass
                bot.send_message(chat_id, "✅ *Thank you!* Your feedback has been sent to the support team.", parse_mode="Markdown")
            else:
                bot.send_message(chat_id, "⚠️ Please send a voice message or text. Use /feedback to try again.")
        except Exception as e:
            bot.send_message(chat_id, f"❌ Could not save feedback: {e}")
