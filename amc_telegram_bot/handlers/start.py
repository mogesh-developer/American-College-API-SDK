from telebot import TeleBot
from telebot.types import Message, ReplyKeyboardRemove
from ..database.sqlite import get_credentials, save_credentials, delete_credentials
from ..keyboards.menu import main_menu, login_menu
from ..utils.session_manager import session_manager
from amc_api import AMCClient, Config
from amc_api.exceptions import LoginError


def register_handlers(bot: TeleBot):

    @bot.message_handler(commands=["start", "help"])
    def cmd_start(message: Message):

        creds = get_credentials(message.chat.id)

        if creds:
            bot.send_message(
                message.chat.id,
                f"Welcome back! You are logged in with Register No: {creds['reg_no']}.\nUse the menu buttons below to fetch information.",
                reply_markup=main_menu()
            )
        else:
            bot.send_message(
                message.chat.id,
                "Welcome to 🎓 AMC Student Bot!\n\nYou are not logged in yet. Tap **🔐 Login** below to register your credentials.",
                parse_mode="Markdown",
                reply_markup=login_menu()
            )

    @bot.message_handler(func=lambda msg: msg.text in ("🔐 Login", "/login"))
    def cmd_login(message: Message):

        msg = bot.send_message(message.chat.id, "Please enter your Register Number:")
        bot.register_next_step_handler(msg, process_reg_no)

    def process_reg_no(message: Message):

        reg_no = (message.text or "").strip()
        if not reg_no or reg_no in ("🔐 Login", "/login", "/start") or reg_no.startswith("/"):
            msg = bot.send_message(
                message.chat.id,
                "⚠️ Please enter a valid **Register Number** (e.g., `25PCS205`):",
                parse_mode="Markdown"
            )
            bot.register_next_step_handler(msg, process_reg_no)
            return

        msg = bot.send_message(message.chat.id, "Please enter your Portal Password (or DOB if not changed):")
        bot.register_next_step_handler(msg, process_dob, reg_no)

    def process_dob(message: Message, reg_no: str):

        dob = message.text.strip()
        loading_msg = bot.send_message(message.chat.id, "Checking credentials and logging in...")

        try:
            config = Config(enable_logging=True)
            client = AMCClient(reg_no=reg_no, dob=dob, config=config)

            # Save credentials & Cache client instance
            save_credentials(message.chat.id, reg_no, dob)
            from ..database.sqlite import update_user_token, save_profile
            if client.session.api_token:
                update_user_token(message.chat.id, client.session.api_token)
            
            # Save profile immediately to database
            profile = client.profile()
            try:
                save_profile(message.chat.id, profile)
            except Exception as p_err:
                pass

            session_manager._clients[message.chat.id] = client

            # Clear stale caches for this user and prefetch in background
            try:
                from ..utils.session_manager import attendance_cache
                from ..utils.cache import user_cache
                import threading
                attendance_cache.pop(message.chat.id, None)
                user_cache.clear_user(message.chat.id)

                def _prefetch(uid, cli):
                    try:
                        sw = cli.subject_wise_attendance()
                        if sw:
                            user_cache.set(uid, "subject_wise_attendance", sw, ttl=600)
                        fa = cli.full_attendance()
                        if fa:
                            user_cache.set(uid, "full_attendance", fa, ttl=600)
                    except Exception:
                        pass

                threading.Thread(target=_prefetch, args=(message.chat.id, client), daemon=True).start()
            except Exception:
                pass

            bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=loading_msg.message_id,
                text=f"Login successful! Welcome, {profile.student_name}."
            )
            bot.send_message(
                message.chat.id,
                "Use the menu buttons below to access your portal resources:",
                reply_markup=main_menu()
            )
        except LoginError as e:
            bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=loading_msg.message_id,
                text=f"❌ Login failed: {e}\nPlease tap **🔐 Login** to try again.",
                parse_mode="Markdown"
            )
        except Exception as e:
            bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=loading_msg.message_id,
                text=f"An error occurred during login: {str(e)}. Please try `/login` again."
            )

    @bot.message_handler(func=lambda msg: msg.text in ("🔓 Logout", "/logout"))
    def cmd_logout(message: Message):

        delete_credentials(message.chat.id)
        session_manager.remove_client(message.chat.id)
        bot.send_message(
            message.chat.id,
            "Logged out successfully. Tap **🔐 Login** below whenever you want to sign in again.",
            parse_mode="Markdown",
            reply_markup=login_menu()
        )
