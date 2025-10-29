"""
Обработчик записи клиентов на услуги
"""

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from datetime import date, datetime

from ..database.database import Database
from ..utils.keyboards import (
    get_services_keyboard, get_masters_keyboard, get_calendar_keyboard,
    get_time_slots_keyboard, get_phone_request_keyboard,
    get_booking_confirmation_keyboard, get_my_bookings_keyboard,
    get_booking_management_keyboard, get_cancel_confirmation_keyboard
)
from ..utils.time_utils import (
    get_today, format_date_russian, generate_time_slots,
    get_working_hours, is_time_passed, parse_date, format_date_short
)
from ..utils.config import config

router = Router()


class BookingStates(StatesGroup):
    """Состояния процесса бронирования"""
    waiting_for_phone = State()
    confirming_booking = State()


@router.callback_query(F.data == "booking_start")
async def start_booking(callback: CallbackQuery, db: Database):
    """Начало процесса записи - выбор услуги"""
    services = await db.get_all_services()
    
    if not services:
        await callback.message.edit_text(
            "❌ К сожалению, услуги временно недоступны."
        )
        await callback.answer()
        return
    
    text = "💅 Выберите услугу:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_services_keyboard(services)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("service_"))
async def select_service(callback: CallbackQuery, db: Database):
    """Выбор услуги -> переход к выбору мастера"""
    service_id = int(callback.data.split("_")[1])
    
    service = await db.get_service(service_id)
    if not service:
        await callback.answer("❌ Услуга не найдена", show_alert=True)
        return
    
    masters = await db.get_all_masters()
    if not masters:
        await callback.answer("❌ Нет доступных мастеров", show_alert=True)
        return
    
    text = f"""💅 Услуга: {service['name']}
💰 Стоимость: {service['price']}₽
⏱ Длительность: {service['duration']} минут

👩‍💼 Выберите мастера:"""
    
    await callback.message.edit_text(
        text,
        reply_markup=get_masters_keyboard(masters, service_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("master_"))
async def select_master(callback: CallbackQuery, db: Database):
    """Выбор мастера -> переход к календарю"""
    parts = callback.data.split("_")
    master_choice = parts[1]
    service_id = int(parts[2])
    
    # Если выбран "любой мастер", берем первого доступного
    if master_choice == "any":
        masters = await db.get_all_masters()
        if not masters:
            await callback.answer("❌ Нет доступных мастеров", show_alert=True)
            return
        master_id = masters[0]['id']
    else:
        master_id = int(master_choice)
    
    # Показываем календарь
    today = get_today()
    year = today.year
    month = today.month
    
    text = "📅 Выберите дату:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_calendar_keyboard(year, month, master_id, service_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("cal_"))
async def navigate_calendar(callback: CallbackQuery):
    """Навигация по календарю"""
    parts = callback.data.split("_")
    year = int(parts[1])
    month = int(parts[2])
    master_id = int(parts[3])
    service_id = int(parts[4])
    
    text = "📅 Выберите дату:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_calendar_keyboard(year, month, master_id, service_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("date_"))
async def select_date(callback: CallbackQuery, db: Database):
    """Выбор даты -> показ доступного времени"""
    parts = callback.data.split("_")
    date_str = parts[1]
    master_id = int(parts[2])
    service_id = int(parts[3])
    
    # Парсим дату
    selected_date = parse_date(date_str)
    
    # Проверяем, что дата не в прошлом
    if selected_date < get_today():
        await callback.answer("❌ Нельзя записаться на прошедшую дату", show_alert=True)
        return
    
    # Получаем рабочие часы мастера
    master = await db.get_master(master_id)
    if not master:
        await callback.answer("❌ Мастер не найден", show_alert=True)
        return
    
    start_time, end_time = get_working_hours(selected_date, master['working_hours'])
    
    if not start_time:
        await callback.answer("❌ Мастер не работает в этот день", show_alert=True)
        return
    
    # Генерируем временные слоты
    time_slots = generate_time_slots(start_time, end_time, 60)
    
    # Получаем занятые слоты
    bookings = await db.get_bookings_by_date(date_str, master_id)
    blocked_slots_data = await db.get_blocked_slots(master_id, date_str)
    
    blocked = []
    for booking in bookings:
        blocked.append(booking['time'])
    for slot in blocked_slots_data:
        blocked.append(slot['time'])
    
    # Фильтруем прошедшее время для сегодняшнего дня
    if selected_date == get_today():
        time_slots = [
            slot for slot in time_slots
            if not is_time_passed(date_str, slot)
        ]
    
    if not time_slots:
        await callback.answer("❌ На эту дату нет доступного времени", show_alert=True)
        return
    
    text = f"""🕐 Выберите время на {format_date_short(selected_date)}:"""
    
    await callback.message.edit_text(
        text,
        reply_markup=get_time_slots_keyboard(time_slots, date_str, master_id, service_id, blocked)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("back_to_calendar_"))
async def back_to_calendar(callback: CallbackQuery):
    """Возврат к календарю"""
    parts = callback.data.split("_")
    master_id = int(parts[3])
    service_id = int(parts[4])
    
    today = get_today()
    year = today.year
    month = today.month
    
    text = "📅 Выберите дату:"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_calendar_keyboard(year, month, master_id, service_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("time_"))
async def select_time(callback: CallbackQuery, db: Database, state: FSMContext):
    """Выбор времени -> запрос телефона или подтверждение"""
    parts = callback.data.split("_")
    date_str = parts[1]
    time_str = parts[2]
    master_id = int(parts[3])
    service_id = int(parts[4])
    
    # Проверяем, что время еще доступно
    service = await db.get_service(service_id)
    is_available = await db.is_slot_available(master_id, date_str, time_str, service['duration'])
    
    if not is_available:
        await callback.answer("❌ Это время уже занято", show_alert=True)
        return
    
    # Сохраняем данные в состояние
    await state.update_data(
        service_id=service_id,
        master_id=master_id,
        date=date_str,
        time=time_str
    )
    
    # Проверяем, есть ли у пользователя телефон
    user = await db.get_user(callback.from_user.id)
    
    if not user.get('phone'):
        # Запрашиваем телефон
        await callback.message.answer(
            "📱 Для завершения записи, пожалуйста, поделитесь номером телефона:",
            reply_markup=get_phone_request_keyboard()
        )
        await state.set_state(BookingStates.waiting_for_phone)
        await callback.message.delete()
    else:
        # Показываем подтверждение
        await show_booking_confirmation(callback.message, db, state, callback.from_user.id)
        await callback.message.delete()
    
    await callback.answer()


@router.message(BookingStates.waiting_for_phone, F.contact)
async def receive_phone(message: Message, db: Database, state: FSMContext):
    """Получение номера телефона"""
    phone = message.contact.phone_number
    
    # Сохраняем телефон
    await db.update_user_phone(message.from_user.id, phone)
    
    # Показываем подтверждение
    await show_booking_confirmation(message, db, state, message.from_user.id)


async def show_booking_confirmation(message: Message, db: Database, state: FSMContext, user_id: int):
    """Показать подтверждение записи"""
    data = await state.get_data()
    
    service = await db.get_service(data['service_id'])
    master = await db.get_master(data['master_id'])
    user = await db.get_user(user_id)
    
    selected_date = parse_date(data['date'])
    
    text = f"""✅ Подтвердите запись:

💅 Услуга: {service['name']}
👩‍💼 Мастер: {master['name']}
📅 Дата: {format_date_russian(selected_date)}
🕐 Время: {data['time']}
⏱ Длительность: {service['duration']} минут
💰 Стоимость: {service['price']}₽

📱 Ваш телефон: {user.get('phone')}"""
    
    # Создаем временную запись
    booking_id = await db.create_booking(
        user_id=user_id,
        service_id=data['service_id'],
        master_id=data['master_id'],
        date=data['date'],
        time=data['time']
    )
    
    await state.update_data(booking_id=booking_id)
    await state.set_state(BookingStates.confirming_booking)
    
    await message.answer(
        text,
        reply_markup=get_booking_confirmation_keyboard(booking_id)
    )


@router.callback_query(F.data.startswith("confirm_booking_"))
async def confirm_booking(callback: CallbackQuery, db: Database, state: FSMContext):
    """Подтверждение записи"""
    booking_id = int(callback.data.split("_")[2])
    
    # Обновляем статус
    await db.update_booking_status(booking_id, "confirmed")
    
    # Получаем информацию о записи
    booking = await db.get_booking(booking_id)
    
    selected_date = parse_date(booking['date'])
    
    success_text = f"""🎉 Вы записаны!

💅 Услуга: {booking['service_name']}
👩‍💼 Мастер: {booking['master_name']}
📅 {format_date_russian(selected_date)}
🕐 {booking['time']}

📍 Адрес: {config.SALON_ADDRESS}
📞 Телефон: {config.SALON_PHONE}

⏰ Мы отправим вам напоминания:
• За день до визита
• За час до визита

Ждем вас! 💅"""
    
    from ..utils.keyboards import get_main_menu_keyboard
    
    await callback.message.edit_text(
        success_text,
        reply_markup=get_main_menu_keyboard()
    )
    
    # Уведомляем админов о новой записи
    admin_ids = config.get_admin_ids()
    for admin_id in admin_ids:
        try:
            admin_text = f"""🔔 Новая запись!

👤 Клиент: {booking['first_name']}
📱 {booking['phone']}
💅 {booking['service_name']}
📅 {format_date_short(selected_date)}, {booking['time']}
👩‍💼 Мастер: {booking['master_name']}"""
            
            await callback.bot.send_message(admin_id, admin_text)
        except:
            pass
    
    await state.clear()
    await callback.answer("✅ Запись подтверждена!")


@router.callback_query(F.data == "cancel_booking_create")
async def cancel_booking_create(callback: CallbackQuery, db: Database, state: FSMContext):
    """Отмена создания записи"""
    data = await state.get_data()
    booking_id = data.get('booking_id')
    
    if booking_id:
        await db.update_booking_status(booking_id, "cancelled")
    
    await state.clear()
    
    from ..utils.keyboards import get_main_menu_keyboard
    
    await callback.message.edit_text(
        "❌ Запись отменена",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "my_bookings")
async def show_my_bookings(callback: CallbackQuery, db: Database):
    """Показать мои записи"""
    # Получаем активные записи
    active_bookings = await db.get_user_bookings(callback.from_user.id, "confirmed")
    pending_bookings = await db.get_user_bookings(callback.from_user.id, "pending")
    
    all_active = active_bookings + pending_bookings
    
    # Фильтруем только будущие записи
    today = get_today()
    future_bookings = [
        b for b in all_active
        if parse_date(b['date']) >= today
    ]
    
    if not future_bookings:
        text = "📅 У вас пока нет активных записей"
        from ..utils.keyboards import get_main_menu_keyboard
        await callback.message.edit_text(
            text,
            reply_markup=get_main_menu_keyboard()
        )
        await callback.answer()
        return
    
    # Получаем историю
    completed = await db.get_user_bookings(callback.from_user.id, "completed")
    loyalty = await db.get_loyalty_progress(callback.from_user.id)
    
    text = f"""📅 Ваши записи:

🟢 Активные:
"""
    
    for booking in future_bookings[:5]:  # Показываем только первые 5
        date_obj = parse_date(booking['date'])
        text += f"• {format_date_short(date_obj)}, {booking['time']} - {booking['service_name']}\n"
    
    if completed:
        text += f"\n⚪ История визитов: {len(completed)}"
    
    text += f"\n\n🎁 Визитов в программе лояльности: {loyalty}/{config.LOYALTY_VISITS_FOR_BONUS}"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_my_bookings_keyboard(future_bookings)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("view_booking_"))
async def view_booking(callback: CallbackQuery, db: Database):
    """Просмотр детальной информации о записи"""
    booking_id = int(callback.data.split("_")[2])
    
    booking = await db.get_booking(booking_id)
    
    if not booking:
        await callback.answer("❌ Запись не найдена", show_alert=True)
        return
    
    # Проверяем, что это запись текущего пользователя
    if booking['user_id'] != callback.from_user.id:
        await callback.answer("❌ Это не ваша запись", show_alert=True)
        return
    
    selected_date = parse_date(booking['date'])
    
    status_emoji = {
        'pending': '⏳',
        'confirmed': '✅',
        'completed': '✅',
        'cancelled': '❌'
    }
    
    status_text = {
        'pending': 'Ожидается подтверждение',
        'confirmed': 'Подтверждена',
        'completed': 'Завершена',
        'cancelled': 'Отменена'
    }
    
    text = f"""📋 Детали записи:

{status_emoji.get(booking['status'], '⏳')} Статус: {status_text.get(booking['status'], 'Неизвестно')}

💅 Услуга: {booking['service_name']}
👩‍💼 Мастер: {booking['master_name']}
📅 Дата: {format_date_russian(selected_date)}
🕐 Время: {booking['time']}
⏱ Длительность: {booking['duration']} минут
💰 Стоимость: {booking['price']}₽

📍 Адрес: {config.SALON_ADDRESS}
📞 Телефон: {config.SALON_PHONE}"""
    
    # Показываем кнопки управления только для активных записей
    if booking['status'] in ['pending', 'confirmed']:
        keyboard = get_booking_management_keyboard(booking_id)
    else:
        from ..utils.keyboards import get_my_bookings_keyboard
        bookings = await db.get_user_bookings(callback.from_user.id, "confirmed")
        keyboard = get_my_bookings_keyboard(bookings)
    
    await callback.message.edit_text(text, reply_markup=keyboard)
    await callback.answer()


@router.callback_query(F.data.startswith("cancel_booking_"))
async def cancel_booking(callback: CallbackQuery, db: Database):
    """Отмена записи (запрос подтверждения)"""
    if callback.data == "cancel_booking_create":
        # Это обрабатывается в другом месте
        return
    
    booking_id = int(callback.data.split("_")[2])
    
    text = "⚠️ Вы уверены, что хотите отменить запись?"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_cancel_confirmation_keyboard(booking_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_cancel_"))
async def confirm_cancel_booking(callback: CallbackQuery, db: Database):
    """Подтверждение отмены записи"""
    booking_id = int(callback.data.split("_")[2])
    
    booking = await db.get_booking(booking_id)
    
    # Проверяем, что это запись текущего пользователя
    if booking['user_id'] != callback.from_user.id:
        await callback.answer("❌ Это не ваша запись", show_alert=True)
        return
    
    # Отменяем запись
    await db.update_booking_status(booking_id, "cancelled")
    
    # Уведомляем админов
    admin_ids = config.get_admin_ids()
    selected_date = parse_date(booking['date'])
    
    for admin_id in admin_ids:
        try:
            admin_text = f"""⚠️ Клиент отменил запись

👤 {booking['first_name']}
💅 {booking['service_name']}
📅 {format_date_short(selected_date)}, {booking['time']}
👩‍💼 Мастер: {booking['master_name']}

Слот освобожден."""
            
            await callback.bot.send_message(admin_id, admin_text)
        except:
            pass
    
    from ..utils.keyboards import get_main_menu_keyboard
    
    await callback.message.edit_text(
        "✅ Запись отменена",
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer("Запись отменена")

