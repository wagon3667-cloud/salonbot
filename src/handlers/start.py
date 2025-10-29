"""
Обработчик команды /start и главного меню
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from ..database.database import Database
from ..utils.config import config
from ..utils.keyboards import get_main_menu_keyboard

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message, db: Database, state: FSMContext):
    """Обработчик команды /start"""
    # Очищаем состояние
    await state.clear()
    
    # Добавляем пользователя в базу
    await db.add_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name
    )
    
    # Проверяем, является ли пользователь админом из .env
    admin_ids = config.get_admin_ids()
    if message.from_user.id in admin_ids:
        await db.set_admin(message.from_user.id, True)
    
    # Выводим user_id в консоль для удобства настройки админов
    print(f"👤 User started bot: {message.from_user.first_name} (ID: {message.from_user.id})")
    
    # Приветственное сообщение
    welcome_text = f"""👋 Добро пожаловать в {config.SALON_NAME}!

Я помогу вам:
✨ Записаться на услугу
📅 Посмотреть свои записи
🎁 Узнать о программе лояльности

Выберите действие:"""
    
    await message.answer(
        welcome_text,
        reply_markup=get_main_menu_keyboard()
    )


@router.callback_query(F.data == "back_to_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    """Возврат в главное меню"""
    await state.clear()
    
    welcome_text = f"""👋 {config.SALON_NAME}

Выберите действие:"""
    
    await callback.message.edit_text(
        welcome_text,
        reply_markup=get_main_menu_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "about")
async def about_salon(callback: CallbackQuery):
    """Информация о салоне"""
    about_text = f"""ℹ️ О салоне

📍 Адрес: {config.SALON_ADDRESS}
📞 Телефон: {config.SALON_PHONE}
🕐 Часы работы: {config.SALON_WORKING_HOURS}

Мы рады видеть вас в нашем салоне!

💅 Профессиональные мастера
✨ Качественные материалы
🎁 Программа лояльности
⏰ Удобная запись онлайн"""
    
    from ..utils.keyboards import get_back_button
    
    await callback.message.edit_text(
        about_text,
        reply_markup=get_back_button()
    )
    await callback.answer()


@router.callback_query(F.data == "ignore")
async def ignore_callback(callback: CallbackQuery):
    """Игнорирование callback для неактивных кнопок"""
    await callback.answer()

