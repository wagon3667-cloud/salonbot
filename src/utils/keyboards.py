"""
Клавиатуры для Telegram бота
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from typing import List, Dict
from datetime import date, timedelta
from .time_utils import MONTH_NAMES_FULL, WEEKDAY_SHORT, get_calendar_dates


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню бота"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="📝 Записаться", callback_data="booking_start")
    )
    builder.row(
        InlineKeyboardButton(text="📅 Мои записи", callback_data="my_bookings"),
        InlineKeyboardButton(text="🎁 Бонусы", callback_data="loyalty")
    )
    builder.row(
        InlineKeyboardButton(text="ℹ️ О салоне", callback_data="about")
    )
    
    return builder.as_markup()


def get_back_button() -> InlineKeyboardMarkup:
    """Кнопка назад"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_main"))
    return builder.as_markup()


def get_services_keyboard(services: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура выбора услуг"""
    builder = InlineKeyboardBuilder()
    
    for service in services:
        text = f"{service['name']} - {service['price']}₽ | {service['duration']} мин"
        builder.row(
            InlineKeyboardButton(
                text=text,
                callback_data=f"service_{service['id']}"
            )
        )
    
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="back_to_main"))
    return builder.as_markup()


def get_masters_keyboard(masters: List[Dict], service_id: int) -> InlineKeyboardMarkup:
    """Клавиатура выбора мастера"""
    builder = InlineKeyboardBuilder()
    
    for master in masters:
        text = f"👩‍💼 {master['name']}"
        builder.row(
            InlineKeyboardButton(
                text=text,
                callback_data=f"master_{master['id']}_{service_id}"
            )
        )
    
    # Кнопка "Любой мастер"
    builder.row(
        InlineKeyboardButton(
            text="👤 Любой мастер (первый свободный)",
            callback_data=f"master_any_{service_id}"
        )
    )
    
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="booking_start"))
    return builder.as_markup()


def get_calendar_keyboard(year: int, month: int, master_id: int, service_id: int) -> InlineKeyboardMarkup:
    """Календарь для выбора даты"""
    builder = InlineKeyboardBuilder()
    
    # Заголовок с месяцем и годом
    month_name = MONTH_NAMES_FULL[month]
    builder.row(
        InlineKeyboardButton(
            text=f"📅 {month_name} {year}",
            callback_data="ignore"
        )
    )
    
    # Заголовок с днями недели
    weekday_buttons = [
        InlineKeyboardButton(text=WEEKDAY_SHORT[i], callback_data="ignore")
        for i in range(7)
    ]
    builder.row(*weekday_buttons)
    
    # Календарь
    calendar = get_calendar_dates(year, month)
    today = date.today()
    
    for week in calendar:
        week_buttons = []
        for day in week:
            if day is None:
                week_buttons.append(
                    InlineKeyboardButton(text=" ", callback_data="ignore")
                )
            elif day < today:
                # Прошедшие дни - неактивны
                week_buttons.append(
                    InlineKeyboardButton(text="·", callback_data="ignore")
                )
            else:
                # Доступные дни
                date_str = day.strftime("%Y-%m-%d")
                week_buttons.append(
                    InlineKeyboardButton(
                        text=str(day.day),
                        callback_data=f"date_{date_str}_{master_id}_{service_id}"
                    )
                )
        builder.row(*week_buttons)
    
    # Навигация по месяцам
    nav_buttons = []
    
    # Предыдущий месяц
    if month == 1:
        prev_month, prev_year = 12, year - 1
    else:
        prev_month, prev_year = month - 1, year
    
    # Только если не прошлый месяц
    if prev_year > today.year or (prev_year == today.year and prev_month >= today.month):
        nav_buttons.append(
            InlineKeyboardButton(
                text="◀️",
                callback_data=f"cal_{prev_year}_{prev_month}_{master_id}_{service_id}"
            )
        )
    else:
        nav_buttons.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
    
    # Следующий месяц
    if month == 12:
        next_month, next_year = 1, year + 1
    else:
        next_month, next_year = month + 1, year
    
    nav_buttons.append(
        InlineKeyboardButton(
            text="▶️",
            callback_data=f"cal_{next_year}_{next_month}_{master_id}_{service_id}"
        )
    )
    
    builder.row(*nav_buttons)
    
    # Кнопка назад
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад",
            callback_data=f"service_{service_id}"
        )
    )
    
    return builder.as_markup()


def get_time_slots_keyboard(slots: List[str], date_str: str, master_id: int, 
                           service_id: int, blocked: List[str] = None) -> InlineKeyboardMarkup:
    """Клавиатура выбора времени"""
    builder = InlineKeyboardBuilder()
    blocked = blocked or []
    
    # Группируем по 3 кнопки в ряд
    row_buttons = []
    for time_slot in slots:
        if time_slot in blocked:
            # Заблокированный слот
            button = InlineKeyboardButton(text="❌", callback_data="ignore")
        else:
            button = InlineKeyboardButton(
                text=time_slot,
                callback_data=f"time_{date_str}_{time_slot}_{master_id}_{service_id}"
            )
        
        row_buttons.append(button)
        
        if len(row_buttons) == 3:
            builder.row(*row_buttons)
            row_buttons = []
    
    # Добавляем оставшиеся кнопки
    if row_buttons:
        builder.row(*row_buttons)
    
    # Кнопка назад
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад к календарю",
            callback_data=f"back_to_calendar_{master_id}_{service_id}"
        )
    )
    
    return builder.as_markup()


def get_phone_request_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура запроса телефона"""
    builder = ReplyKeyboardBuilder()
    builder.row(
        KeyboardButton(text="📱 Отправить номер телефона", request_contact=True)
    )
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)


def get_booking_confirmation_keyboard(booking_id: int) -> InlineKeyboardMarkup:
    """Клавиатура подтверждения записи"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text="✅ Подтвердить",
            callback_data=f"confirm_booking_{booking_id}"
        ),
        InlineKeyboardButton(
            text="❌ Отменить",
            callback_data="cancel_booking_create"
        )
    )
    
    return builder.as_markup()


def get_booking_management_keyboard(booking_id: int) -> InlineKeyboardMarkup:
    """Клавиатура управления записью"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text="❌ Отменить запись",
            callback_data=f"cancel_booking_{booking_id}"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад",
            callback_data="my_bookings"
        )
    )
    
    return builder.as_markup()


def get_my_bookings_keyboard(bookings: List[Dict]) -> InlineKeyboardMarkup:
    """Клавиатура просмотра записей"""
    builder = InlineKeyboardBuilder()
    
    for booking in bookings:
        date_short = booking['date'].split('-')[2] + '.' + booking['date'].split('-')[1]
        text = f"{date_short} {booking['time']} - {booking['service_name']}"
        builder.row(
            InlineKeyboardButton(
                text=text,
                callback_data=f"view_booking_{booking['id']}"
            )
        )
    
    builder.row(InlineKeyboardButton(text="◀️ Главное меню", callback_data="back_to_main"))
    return builder.as_markup()


def get_admin_menu_keyboard(bookings_today: int = 0) -> InlineKeyboardMarkup:
    """Главное меню админки"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text=f"📅 Записи на сегодня ({bookings_today})",
            callback_data="admin_today"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="📆 Записи на неделю",
            callback_data="admin_week"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="🚫 Заблокировать время",
            callback_data="admin_block"
        ),
        InlineKeyboardButton(
            text="📊 Статистика",
            callback_data="admin_stats"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="👥 База клиентов",
            callback_data="admin_clients"
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="◀️ Главное меню",
            callback_data="back_to_main"
        )
    )
    
    return builder.as_markup()


def get_admin_booking_keyboard(booking_id: int, status: str) -> InlineKeyboardMarkup:
    """Клавиатура управления записью для админа"""
    builder = InlineKeyboardBuilder()
    
    if status == "pending":
        builder.row(
            InlineKeyboardButton(
                text="✅ Подтвердить",
                callback_data=f"admin_confirm_{booking_id}"
            )
        )
    
    if status in ["pending", "confirmed"]:
        builder.row(
            InlineKeyboardButton(
                text="✅ Завершить",
                callback_data=f"admin_complete_{booking_id}"
            )
        )
        builder.row(
            InlineKeyboardButton(
                text="❌ Отменить",
                callback_data=f"admin_cancel_{booking_id}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад",
            callback_data="admin_today"
        )
    )
    
    return builder.as_markup()


def get_block_date_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора даты для блокировки"""
    builder = InlineKeyboardBuilder()
    
    today = date.today()
    
    builder.row(
        InlineKeyboardButton(
            text="Сегодня",
            callback_data=f"block_date_{today.strftime('%Y-%m-%d')}"
        )
    )
    
    tomorrow = today + timedelta(days=1)
    builder.row(
        InlineKeyboardButton(
            text="Завтра",
            callback_data=f"block_date_{tomorrow.strftime('%Y-%m-%d')}"
        )
    )
    
    builder.row(
        InlineKeyboardButton(
            text="Другая дата",
            callback_data="block_date_custom"
        )
    )
    
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад",
            callback_data="admin_menu"
        )
    )
    
    return builder.as_markup()


def get_cancel_confirmation_keyboard(booking_id: int) -> InlineKeyboardMarkup:
    """Подтверждение отмены записи"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(
            text="✅ Да, отменить",
            callback_data=f"confirm_cancel_{booking_id}"
        ),
        InlineKeyboardButton(
            text="❌ Нет",
            callback_data=f"view_booking_{booking_id}"
        )
    )
    
    return builder.as_markup()

