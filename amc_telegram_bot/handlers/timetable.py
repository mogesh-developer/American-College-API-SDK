from telebot import TeleBot
from telebot.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from ..utils.sdk_helper import get_client_for_user, UserNotRegistered
from amc_api.exceptions import LoginError, AMCException
from datetime import datetime


def get_day_order_keyboard():
    markup = InlineKeyboardMarkup(row_width=3)
    markup.add(
        InlineKeyboardButton("D1", callback_data="timetable_D1"),
        InlineKeyboardButton("D2", callback_data="timetable_D2"),
        InlineKeyboardButton("D3", callback_data="timetable_D3"),
        InlineKeyboardButton("D4", callback_data="timetable_D4"),
        InlineKeyboardButton("D5", callback_data="timetable_D5"),
        InlineKeyboardButton("D6", callback_data="timetable_D6"),
    )
    return markup


def format_schedule_from_api(tt_obj):
    """
    Format schedule dynamically from college API Timetable response object in a clean table layout.
    """
    if tt_obj.is_holiday:
        h_name = tt_obj.holiday.holiday_name if tt_obj.holiday else "Holiday"
        return f"🏖️ *Today is a Holiday / No Class Scheduled:* `{h_name}` 🏖️\n\n"

    if not tt_obj.schedule:
        return "ℹ️ *No classes scheduled for today in the portal.* 🏖️\n\n"

    lines = ["📝 *Today's Schedule:*", "```", f"{'Hr':<3} {'Subject':<22} {'Staff':<8}", "-" * 35]
    for item in tt_obj.schedule:
        sub_name = (item.subject_name or (f"Subject #{item.subject_id}" if item.subject_id else "Class"))[:21]
        staff = (item.teacher_name or "-")[:8]
        lines.append(f"H{item.hour:<2} {sub_name:<22} {staff:<8}")
    lines.append("```\n")

    return "\n".join(lines)


def format_day_order_message(day_order, schedule):
    text = (
        f"📅 *TIME TABLE: {day_order}* 📅\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
    )
    if not schedule:
        text += "ℹ️ *No predefined timetable entries found for this day order.*\n\n"
    else:
        lines = ["```", f"{'Hr':<3} {'Subject':<22} {'Staff':<8}", "-" * 35]
        for entry in schedule:
            name = (entry.get("name") or entry.get("code") or "Subject")[:21]
            staff = (entry.get("staff") or "-")[:8]
            lines.append(f"H{entry['hour']:<2} {name:<22} {staff:<8}")
        lines.append("```\n")
        text += "\n".join(lines)
    text += (
        "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🔍 *Select a Day Order below to view its schedule:*"
    )
    return text


def register_handlers(bot: TeleBot):

    @bot.message_handler(func=lambda msg: msg.text in ("📅 Timetable", "/timetable"))
    def cmd_timetable(message: Message):
        try:
            client = get_client_for_user(message.chat.id)
        except UserNotRegistered:
            bot.send_message(message.chat.id, "❌ *Access Denied.*\nPlease login first using /login.", parse_mode="Markdown")
            return
        except LoginError:
            bot.send_message(message.chat.id, "❌ *Authentication Error.*\nYour stored credentials seem to be invalid. Please login again using /login.", parse_mode="Markdown")
            return
        except Exception as e:
            bot.send_message(message.chat.id, f"❌ *Connection Error:*\nUnable to reach the college portal: `{str(e)}`", parse_mode="Markdown")
            return

        loading_msg = bot.send_message(message.chat.id, "🔄 *Loading timetable from college portal...*", parse_mode="Markdown")

        try:
            # 1. Fetch live dynamic day order and status from portal API
            day_val_str = "Unknown"
            try:
                day_val_obj = client.timetable_day_value()
                if day_val_obj:
                    if day_val_obj.is_holiday:
                        day_val_str = "Holiday"
                    elif day_val_obj.day_order_text:
                        day_val_str = f"Day Order {day_val_obj.day_order_text}"
            except Exception:
                pass

            text = (
                "📅 *TIMETABLE & SCHEDULE REPORT*\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"📅 *Date:* `{datetime.now().strftime('%d-%m-%Y')}`\n"
                f"ℹ️ *Status:* `{day_val_str}`\n\n"
            )

            # 2. Fetch live dynamic schedule directly from the portal
            try:
                tt = client.timetable(type_str="today")
                if tt:
                    text += format_schedule_from_api(tt)
            except Exception:
                text += "ℹ️ *Unable to load today's schedule from portal.*\n\n"

            text += (
                "━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🔍 *Select a Day Order below to view its schedule:*"
            )

            bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=loading_msg.message_id,
                text=text,
                reply_markup=get_day_order_keyboard(),
                parse_mode="Markdown"
            )
        except Exception as e:
            text = (
                "📅 *TIMETABLE & SCHEDULE REPORT*\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
                f"❌ *Error loading timetable:* `{str(e)}`\n\n"
                "🔍 *Select a Day Order below to view its schedule:*"
            )
            bot.edit_message_text(
                chat_id=message.chat.id,
                message_id=loading_msg.message_id,
                text=text,
                reply_markup=get_day_order_keyboard(),
                parse_mode="Markdown"
            )

    @bot.callback_query_handler(func=lambda call: call.data.startswith("timetable_"))
    def handle_timetable_callback(call):
        day_order = call.data.split("_")[1]
        bot.answer_callback_query(call.id, f"Loading {day_order}...")
        day_num = int(day_order.replace("D", "")) if day_order.startswith("D") and day_order[1:].isdigit() else None
        schedule = []

        try:
            from ..utils.cache import user_cache
            chat_id = call.message.chat.id
            full_att = user_cache.get(chat_id, "full_attendance")
            if not full_att:
                client = get_client_for_user(chat_id)
                full_att = client.full_attendance()
                if full_att:
                    user_cache.set(chat_id, "full_attendance", full_att, ttl=600)
            if full_att and full_att.dayorder_records and day_num is not None:
                valid_vals = {str(day_num), day_order, f"Day {day_num}", f"Day Order {day_num}"}
                for rec in full_att.dayorder_records:
                    if str(rec.day_value).strip() in valid_vals and rec.timetable:
                        for item in rec.timetable:
                            schedule.append({
                                "hour": item.hour_value,
                                "code": item.subject_code,
                                "name": item.subject_name or item.short_name or item.subject_code,
                                "staff": item.teacher_name or "-"
                            })
                        break
        except Exception:
            pass

        if not schedule:
            # Query live portal timetable using a known date for that Day Order from the 2026-27 Academic Calendar
            DAY_ORDER_DATES = {
                "D1": "2026-12-07",
                "D2": "2026-12-08",
                "D3": "2026-12-09",
                "D4": "2026-12-10",
                "D5": "2026-12-11",
                "D6": "2026-12-14",
            }
            target_date = DAY_ORDER_DATES.get(day_order)
            if target_date:
                try:
                    client = get_client_for_user(call.message.chat.id)
                    tt = client.timetable(type_str="today", date_str=target_date)
                    if tt and tt.schedule:
                        for item in tt.schedule:
                            schedule.append({
                                "hour": item.hour,
                                "code": "",
                                "name": item.subject_name or (f"Subject #{item.subject_id}" if item.subject_id else "Class"),
                                "staff": item.teacher_name or "-"
                            })
                except Exception:
                    pass

        text = format_day_order_message(day_order, schedule)

        try:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=text,
                reply_markup=get_day_order_keyboard(),
                parse_mode="Markdown"
            )
        except Exception:
            pass
