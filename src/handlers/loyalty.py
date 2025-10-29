"""
Обработчик программы лояльности
"""

from aiogram import Router, F
from aiogram.types import CallbackQuery

from ..database.database import Database
from ..utils.config import config
from ..utils.keyboards import get_back_button

router = Router()


@router.callback_query(F.data == "loyalty")
async def show_loyalty(callback: CallbackQuery, db: Database):
    """Показать информацию о программе лояльности"""
    user_id = callback.from_user.id
    
    # Получаем текущий прогресс
    visits = await db.get_loyalty_progress(user_id)
    
    # Получаем завершенные записи для истории
    completed = await db.get_user_bookings(user_id, "completed")
    total_completed = len(completed)
    
    # Вычисляем прогресс
    current_progress = visits % config.LOYALTY_VISITS_FOR_BONUS
    remaining = config.LOYALTY_VISITS_FOR_BONUS - current_progress
    
    # Процент заполнения
    percentage = (current_progress / config.LOYALTY_VISITS_FOR_BONUS) * 100
    
    # Прогресс-бар
    filled = int(percentage / 10)
    progress_bar = "█" * filled + "░" * (10 - filled)
    
    # Проверяем, есть ли доступный бонус
    has_bonus = visits >= config.LOYALTY_VISITS_FOR_BONUS
    
    if has_bonus:
        text = f"""🎉 У вас доступен БОНУС!

Вы можете получить бесплатный визит!

Визитов: {visits}

🎁 При следующей записи на услугу до 3000₽
вы получите её БЕСПЛАТНО!

Бонус будет активирован автоматически.

История:
Всего завершенных визитов: {total_completed}"""
    else:
        text = f"""🎁 Программа лояльности

Ваши визиты: {current_progress} / {config.LOYALTY_VISITS_FOR_BONUS}

{progress_bar} {int(percentage)}%

Еще {remaining} {"визит" if remaining == 1 else "визита" if remaining < 5 else "визитов"} до бонуса!

🎉 Каждый {config.LOYALTY_VISITS_FOR_BONUS}-й визит - БЕСПЛАТНО!

Бонус действует на любую услугу
до 3000₽

История:
Всего завершенных визитов: {total_completed}"""
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_button()
    )
    await callback.answer()

