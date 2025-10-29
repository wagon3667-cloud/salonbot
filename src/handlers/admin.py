"""
Админ-панель для управления салоном
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from datetime import date, timedelta

from ..database.database import Database
from ..utils.keyboards import (
    get_admin_menu_keyboard, get_admin_booking_keyboard,
    get_back_button
)
from ..utils.time_utils import (
    get_today, get_date_str, format_date_russian,
    format_date_short, parse_date
)
from ..utils.config import config

router = Router()


async def is_admin(user_id: int, db: Database) -> bool:
    """Проверка прав администратора"""
    return await db.is_admin(user_id)


@router.message(Command("admin"))
async def cmd_admin(message: Message, db: Database):
    """Команда для входа в админ-панель"""
    if not await is_admin(message.from_user.id, db):
        await message.answer("❌ У вас нет доступа к админ-панели")
        return
    
    today = get_today()
    today_str = get_date_str(today)
    bookings_today = await db.get_bookings_by_date(today_str)
    bookings_today_count = len([b for b in bookings_today if b['status'] != 'cancelled'])
    
    text = f"""👨‍💼 Панель администратора

Добро пожаловать, {message.from_user.first_name}!

Выберите действие:"""
    
    await message.answer(
        text,
        reply_markup=get_admin_menu_keyboard(bookings_today_count)
    )


@router.callback_query(F.data == "admin_menu")
async def show_admin_menu(callback: CallbackQuery, db: Database):
    """Показать главное меню админки"""
    if not await is_admin(callback.from_user.id, db):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    today = get_today()
    today_str = get_date_str(today)
    bookings_today = await db.get_bookings_by_date(today_str)
    bookings_today_count = len([b for b in bookings_today if b['status'] != 'cancelled'])
    
    text = f"""👨‍💼 Панель администратора

Выберите действие:"""
    
    await callback.message.edit_text(
        text,
        reply_markup=get_admin_menu_keyboard(bookings_today_count)
    )
    await callback.answer()


@router.callback_query(F.data == "admin_today")
async def admin_today_bookings(callback: CallbackQuery, db: Database):
    """Записи на сегодня"""
    if not await is_admin(callback.from_user.id, db):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    today = get_today()
    today_str = get_date_str(today)
    bookings = await db.get_bookings_by_date(today_str)
    
    # Фильтруем неотмененные
    active_bookings = [b for b in bookings if b['status'] != 'cancelled']
    
    if not active_bookings:
        text = f"📅 Записи на сегодня ({format_date_short(today)})\n\nНет записей"
        await callback.message.edit_text(
            text,
            reply_markup=get_back_button()
        )
        await callback.answer()
        return
    
    # Группируем по времени
    active_bookings.sort(key=lambda x: x['time'])
    
    text = f"📅 Записи на сегодня ({format_date_short(today)}):\n\n"
    
    total_revenue = 0
    
    for booking in active_bookings:
        status_emoji = {
            'pending': '⏳',
            'confirmed': '✅',
            'completed': '✅'
        }
        
        emoji = status_emoji.get(booking['status'], '⏳')
        
        text += f"""{emoji} {booking['time']} - {booking['first_name']}
📱 {booking['phone']}
💅 {booking['service_name']} | {booking['price']}₽
👩‍💼 {booking['master_name']}

"""
        
        if booking['status'] in ['confirmed', 'completed']:
            total_revenue += booking['price']
    
    text += f"Всего: {len(active_bookings)} записей\n"
    text += f"💰 Выручка: {total_revenue}₽"
    
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    
    # Добавляем кнопки для каждой записи
    for booking in active_bookings[:10]:  # Показываем первые 10
        time_name = f"{booking['time']} {booking['first_name'][:10]}"
        builder.row(
            InlineKeyboardButton(
                text=time_name,
                callback_data=f"admin_view_{booking['id']}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад",
            callback_data="admin_menu"
        )
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_view_"))
async def admin_view_booking(callback: CallbackQuery, db: Database):
    """Просмотр записи в админке"""
    if not await is_admin(callback.from_user.id, db):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    booking_id = int(callback.data.split("_")[2])
    booking = await db.get_booking(booking_id)
    
    if not booking:
        await callback.answer("❌ Запись не найдена", show_alert=True)
        return
    
    selected_date = parse_date(booking['date'])
    
    status_text = {
        'pending': '⏳ Ожидается',
        'confirmed': '✅ Подтверждена',
        'completed': '✅ Завершена',
        'cancelled': '❌ Отменена'
    }
    
    text = f"""📋 Запись #{booking_id}

Статус: {status_text.get(booking['status'], 'Неизвестно')}

👤 Клиент: {booking['first_name']}
📱 Телефон: {booking['phone']}

💅 Услуга: {booking['service_name']}
👩‍💼 Мастер: {booking['master_name']}

📅 Дата: {format_date_russian(selected_date)}
🕐 Время: {booking['time']}
⏱ Длительность: {booking['duration']} минут
💰 Стоимость: {booking['price']}₽"""
    
    await callback.message.edit_text(
        text,
        reply_markup=get_admin_booking_keyboard(booking_id, booking['status'])
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_confirm_"))
async def admin_confirm_booking(callback: CallbackQuery, db: Database):
    """Подтверждение записи админом"""
    if not await is_admin(callback.from_user.id, db):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    booking_id = int(callback.data.split("_")[2])
    
    await db.update_booking_status(booking_id, "confirmed")
    
    # Уведомляем клиента
    booking = await db.get_booking(booking_id)
    try:
        selected_date = parse_date(booking['date'])
        client_text = f"""✅ Ваша запись подтверждена!

💅 {booking['service_name']}
📅 {format_date_russian(selected_date)}
🕐 {booking['time']}
👩‍💼 Мастер: {booking['master_name']}

📍 {config.SALON_ADDRESS}

Ждем вас!"""
        
        await callback.bot.send_message(booking['user_id'], client_text)
    except:
        pass
    
    await callback.answer("✅ Запись подтверждена")
    
    # Обновляем отображение
    await admin_view_booking(callback, db)


@router.callback_query(F.data.startswith("admin_complete_"))
async def admin_complete_booking(callback: CallbackQuery, db: Database):
    """Завершение визита"""
    if not await is_admin(callback.from_user.id, db):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    booking_id = int(callback.data.split("_")[2])
    booking = await db.get_booking(booking_id)
    
    await db.update_booking_status(booking_id, "completed")
    
    # Увеличиваем счетчик лояльности
    await db.increment_loyalty(booking['user_id'])
    
    # Проверяем, заработал ли клиент бонус
    loyalty = await db.get_loyalty_progress(booking['user_id'])
    
    if loyalty >= config.LOYALTY_VISITS_FOR_BONUS:
        # Клиент заработал бонус!
        try:
            bonus_text = f"""🎉 Поздравляем!

Вы заработали БОНУС в программе лояльности!

🎁 Ваш следующий визит на услугу до 3000₽ - БЕСПЛАТНО!

Бонус активируется автоматически при следующей записи."""
            
            await callback.bot.send_message(booking['user_id'], bonus_text)
        except:
            pass
    
    await callback.answer("✅ Визит завершен, лояльность обновлена")
    
    # Обновляем отображение
    await admin_view_booking(callback, db)


@router.callback_query(F.data.startswith("admin_cancel_"))
async def admin_cancel_booking(callback: CallbackQuery, db: Database):
    """Отмена записи админом"""
    if not await is_admin(callback.from_user.id, db):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    booking_id = int(callback.data.split("_")[2])
    booking = await db.get_booking(booking_id)
    
    await db.update_booking_status(booking_id, "cancelled")
    
    # Уведомляем клиента
    try:
        selected_date = parse_date(booking['date'])
        client_text = f"""❌ Ваша запись отменена

💅 {booking['service_name']}
📅 {format_date_short(selected_date)}, {booking['time']}

По вопросам звоните: {config.SALON_PHONE}"""
        
        await callback.bot.send_message(booking['user_id'], client_text)
    except:
        pass
    
    await callback.answer("❌ Запись отменена")
    
    # Возвращаемся к списку
    await admin_today_bookings(callback, db)


@router.callback_query(F.data == "admin_week")
async def admin_week_bookings(callback: CallbackQuery, db: Database):
    """Записи на неделю"""
    if not await is_admin(callback.from_user.id, db):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    today = get_today()
    
    text = "📆 Записи на неделю:\n\n"
    
    total_bookings = 0
    total_revenue = 0
    
    for i in range(7):
        day = today + timedelta(days=i)
        day_str = get_date_str(day)
        bookings = await db.get_bookings_by_date(day_str)
        active = [b for b in bookings if b['status'] != 'cancelled']
        
        if active:
            day_revenue = sum(b['price'] for b in active if b['status'] in ['confirmed', 'completed'])
            total_bookings += len(active)
            total_revenue += day_revenue
            
            text += f"{format_date_short(day)}: {len(active)} записей | {day_revenue}₽\n"
    
    text += f"\n📊 Итого: {total_bookings} записей\n"
    text += f"💰 Выручка: {total_revenue}₽"
    
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад",
            callback_data="admin_menu"
        )
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data == "admin_stats")
async def admin_statistics(callback: CallbackQuery, db: Database):
    """Статистика салона"""
    if not await is_admin(callback.from_user.id, db):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    # Статистика за месяц
    today = get_today()
    month_start = today.replace(day=1)
    month_start_str = get_date_str(month_start)
    today_str = get_date_str(today)
    
    stats = await db.get_stats(month_start_str, today_str)
    
    text = f"""📊 Статистика

📅 Период: Текущий месяц

Записей: {stats.get('total', 0)}
💰 Выручка: {stats.get('revenue', 0) or 0}₽
"""
    
    if stats.get('total'):
        avg_check = (stats.get('revenue', 0) or 0) // stats['total']
        text += f"💵 Средний чек: {avg_check}₽\n"
    
    text += f"\n👥 Всего клиентов: {stats.get('total_clients', 0)}\n"
    
    # Топ услуги
    if stats.get('top_services'):
        text += "\n🏆 Популярные услуги:\n"
        for i, service in enumerate(stats['top_services'][:5], 1):
            text += f"{i}. {service['name']} - {service['count']} раз\n"
    
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад",
            callback_data="admin_menu"
        )
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data == "admin_clients")
async def admin_clients(callback: CallbackQuery, db: Database):
    """База клиентов"""
    if not await is_admin(callback.from_user.id, db):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    clients = await db.get_all_clients(20)
    
    text = f"👥 База клиентов ({len(clients)})\n\n"
    
    for client in clients[:10]:  # Показываем первых 10
        name = client['first_name'] or 'Без имени'
        phone = client['phone'] or 'Нет телефона'
        visits = client['total_visits'] or 0
        
        text += f"• {name} | {phone}\n"
        text += f"  Визитов: {visits}\n\n"
    
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад",
            callback_data="admin_menu"
        )
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data == "admin_block")
async def admin_block_time(callback: CallbackQuery, db: Database):
    """Блокировка времени"""
    if not await is_admin(callback.from_user.id, db):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return
    
    text = """🚫 Блокировка времени

Эта функция позволяет заблокировать время для записи (обед, выходной, личное).

Для настройки обратитесь к разработчику или используйте прямой доступ к базе данных."""
    
    from aiogram.utils.keyboard import InlineKeyboardBuilder
    from aiogram.types import InlineKeyboardButton
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="◀️ Назад",
            callback_data="admin_menu"
        )
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=builder.as_markup()
    )
    await callback.answer()

